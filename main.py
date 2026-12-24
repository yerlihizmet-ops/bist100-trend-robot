import json
import logging
import os
from datetime import datetime, time, timedelta
from pathlib import Path
from time import sleep
from zoneinfo import ZoneInfo

import pandas as pd
import requests
import yfinance as yf

from signal_engine import Candle, analyze_candles
from signal_state import load_state, save_state
from universe import load_universe


LOGGER = logging.getLogger("bist100")
ISTANBUL = ZoneInfo("Europe/Istanbul")
TICKER_BATCH_SIZE = 20
MAX_DATA_AGE = timedelta(minutes=20)
BAR_INTERVAL = timedelta(minutes=5)
MINIMUM_HISTORY = 22
STATE_FILE = Path(os.getenv("SIGNAL_STATE_FILE", "state/signal-state.json"))
REPORT_FILE = Path(os.getenv("SCAN_REPORT_FILE", "scan-report.json"))
UNIVERSE_FILE = Path(__file__).with_name("bist100_tickers.json")

TOKEN = os.getenv("TELEGRAM_TOKEN")
CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")


def is_market_open(now: datetime) -> bool:
    return now.weekday() < 5 and time(10, 0) <= now.timetz().replace(tzinfo=None) < time(18, 0)


def _ticker_frame(data: pd.DataFrame, ticker: str, batch: list[str]) -> pd.DataFrame | None:
    if isinstance(data.columns, pd.MultiIndex):
        for level in range(data.columns.nlevels):
            if ticker in data.columns.get_level_values(level):
                return data.xs(ticker, axis=1, level=level, drop_level=True)
        return None
    return data if len(batch) == 1 else None


def download_market_data(symbols: list[str]) -> tuple[dict[str, pd.DataFrame], list[str]]:
    frames: dict[str, pd.DataFrame] = {}
    issues: list[str] = []
    for offset in range(0, len(symbols), TICKER_BATCH_SIZE):
        batch = symbols[offset : offset + TICKER_BATCH_SIZE]
        downloaded = None
        last_error = None
        for attempt in range(3):
            try:
                downloaded = yf.download(
                    tickers=batch,
                    period="5d",
                    interval="5m",
                    group_by="ticker",
                    progress=False,
                    auto_adjust=False,
                    prepost=False,
                    threads=True,
                    timeout=30,
                )
                if downloaded is not None and not downloaded.empty:
                    break
                last_error = "veri kaynagi bos yanit verdi"
            except Exception as error:
                last_error = str(error)
            if attempt < 2:
                LOGGER.warning(
                    "Veri istegi %d/3 basarisiz; yeniden denenecek: %s",
                    attempt + 1,
                    ", ".join(batch),
                )
                sleep(2 ** (attempt + 1))

        if downloaded is None or downloaded.empty:
            LOGGER.error("5 dakikalik veri yok: %s (%s)", ", ".join(batch), last_error)
            issues.extend(f"{symbol}: veri istegi basarisiz ({last_error})" for symbol in batch)
            continue

        for symbol in batch:
            frame = _ticker_frame(downloaded, symbol, batch)
            if frame is None or frame.empty:
                LOGGER.error("5 dakikalik mum verisi yok: %s", symbol)
                issues.append(f"{symbol}: 5 dakikalik mum verisi yok")
                continue
            frames[symbol] = frame
    return frames, issues


def _to_istanbul(value) -> datetime:
    timestamp = pd.Timestamp(value)
    if timestamp.tzinfo is None:
        timestamp = timestamp.tz_localize(ISTANBUL)
    else:
        timestamp = timestamp.tz_convert(ISTANBUL)
    return timestamp.to_pydatetime()


def completed_candles(frame: pd.DataFrame, now: datetime) -> list[Candle]:
    required = {"Open", "High", "Low", "Close", "Volume"}
    if not required.issubset(frame.columns):
        raise ValueError("OHLCV sutunlari eksik")

    candles = []
    for timestamp, row in frame.sort_index().iterrows():
        candle_time = _to_istanbul(timestamp)
        if candle_time + BAR_INTERVAL > now:
            continue
        values = {}
        for field in required:
            value = row[field]
            if pd.isna(value):
                break
            values[field] = float(value)
        if len(values) != len(required):
            continue
        candles.append(
            Candle(
                timestamp=candle_time,
                open=values["Open"],
                high=values["High"],
                low=values["Low"],
                close=values["Close"],
                volume=values["Volume"],
            )
        )
    return candles


def send_telegram(message: str) -> None:
    if not TOKEN or not CHAT_ID:
        raise RuntimeError("TELEGRAM_TOKEN veya TELEGRAM_CHAT_ID GitHub Secrets'ta tanimli degil")

    response = requests.post(
        f"https://api.telegram.org/bot{TOKEN}/sendMessage",
        data={"chat_id": CHAT_ID, "text": message},
        timeout=20,
    )
    response.raise_for_status()
    result = response.json()
    if not result.get("ok"):
        raise RuntimeError("Telegram API bildirimi kabul etmedi")


def signal_message(
    symbol: str,
    signal,
    data_age: timedelta,
    universe_as_of,
) -> str:
    target1, target2, target3 = signal.targets
    age_minutes = max(0, int(data_age.total_seconds() // 60))
    return (
        "BIST 100 · 5 dakika sinyali\n"
        f"Hisse: {symbol.removesuffix('.IS')}\n"
        f"Sinyal: {signal.direction}\n"
        f"Fiyat: {signal.price:.2f}\n"
        f"RSI 14: {signal.rsi:.1f}\n"
        f"Hacim: {signal.volume_ratio:.2f}x (onceki 20 mum ortalamasi)\n"
        f"Stop: {signal.stop:.2f}\n"
        f"T1: {target1:.2f} | T2: {target2:.2f} | T3: {target3:.2f}\n"
        f"Son mum: {signal.candle_time:%Y-%m-%d %H:%M:%S} Europe/Istanbul\n"
        f"Uyelik referansi: {universe_as_of.isoformat()}\n"
        f"Veri kaynagi: Yahoo Finance; mum yasi ~{age_minutes} dk "
        "(gercek zamanli olmayabilir)"
    )


def write_report(report: dict) -> None:
    REPORT_FILE.write_text(
        json.dumps(report, ensure_ascii=False, indent=2, default=str) + "\n",
        encoding="utf-8",
    )


def scan() -> int:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    if not TOKEN or not CHAT_ID:
        LOGGER.error("TELEGRAM_TOKEN veya TELEGRAM_CHAT_ID eksik; tarama baslatilmadi")
        return 2

    try:
        universe = load_universe(UNIVERSE_FILE)
        state = load_state(STATE_FILE)
    except (OSError, ValueError, KeyError, json.JSONDecodeError):
        LOGGER.exception("Hisse listesi veya tekrar-bildirim durumu okunamadi; guvenli durus")
        return 2

    now = datetime.now(ISTANBUL)
    universe_age = (now.date() - universe["as_of"]).days
    LOGGER.info(
        "BIST 100 evreni: %d sembol, kaynak goruntusu %s (%d gun once), %s",
        len(universe["symbols"]),
        universe["as_of"],
        universe_age,
        universe["source"],
    )
    if universe_age > 90:
        LOGGER.warning(
            "BIST bilesen listesi 90 gunden eski; resmi guncel uyelik bu oturumda dogrulanamiyor"
        )

    market_open = is_market_open(now)
    if not market_open:
        LOGGER.info("BIST normal seansi kapali; eski mumlardan Telegram sinyali gonderilmeyecek")

    frames, issues = download_market_data(universe["symbols"])
    scanned = 0
    sent = 0
    suppressed = 0
    for symbol in universe["symbols"]:
        frame = frames.get(symbol)
        if frame is None:
            continue
        try:
            candles = completed_candles(frame, now)
            if len(candles) < MINIMUM_HISTORY:
                raise ValueError(f"yeterli tamamlanmis 5 dakikalik mum yok ({len(candles)})")

            last_candle = candles[-1]
            data_age = now - last_candle.timestamp
            LOGGER.info(
                "%s son tamamlanmis mum=%s veri_yasi=%.1f dk",
                symbol,
                last_candle.timestamp.isoformat(),
                data_age.total_seconds() / 60,
            )
            if data_age < timedelta(0):
                raise ValueError("son mum gelecekte zamanlanmis")
            if market_open and data_age > MAX_DATA_AGE:
                raise ValueError(
                    f"veri gecikmesi {data_age.total_seconds() / 60:.1f} dk "
                    f"(izin verilen en fazla {MAX_DATA_AGE.total_seconds() / 60:.0f} dk)"
                )
            scanned += 1

            if not market_open:
                continue
            signal = analyze_candles(candles)
            if signal is None:
                continue
            previous = state.get(symbol, {})
            if previous.get("direction") == signal.direction:
                suppressed += 1
                LOGGER.info("%s %s sinyali yinelenmedi; onceki bildirim mevcut", symbol, signal.direction)
                continue

            try:
                send_telegram(
                    signal_message(symbol, signal, data_age, universe["as_of"])
                )
                state[symbol] = {
                    "direction": signal.direction,
                    "candle_time": signal.candle_time.isoformat(),
                }
                save_state(STATE_FILE, state)
                sent += 1
                LOGGER.info("%s %s Telegram'a gonderildi", symbol, signal.direction)
            except (OSError, requests.RequestException, ValueError, RuntimeError):
                LOGGER.exception("%s %s Telegram bildirimi basarisiz", symbol, signal.direction)
                issues.append(f"{symbol}: {signal.direction} bildirimi gonderilemedi")
        except Exception as error:
            LOGGER.exception("%s taramasi basarisiz: %s", symbol, error)
            issues.append(f"{symbol}: {error}")

    LOGGER.info(
        "Tarama ozeti: %d/%d hisse incelendi, %d sinyal gonderildi, "
        "%d yinelenen sinyal engellendi, %d sorun",
        scanned,
        len(universe["symbols"]),
        sent,
        suppressed,
        len(issues),
    )
    if issues:
        LOGGER.error("Veri/bildirim sorunlari (%d):\n- %s", len(issues), "\n- ".join(issues))

    write_report(
        {
            "scan_time": now.isoformat(),
            "data_source": "Yahoo Finance via yfinance; intraday data may be delayed",
            "bar_interval": "5m",
            "market_open": market_open,
            "universe_as_of": universe["as_of"].isoformat(),
            "universe_age_days": universe_age,
            "universe_source": universe["source"],
            "universe_size": len(universe["symbols"]),
            "symbols_with_usable_data": scanned,
            "signals_sent": sent,
            "duplicate_signals_suppressed": suppressed,
            "issues": issues,
        }
    )
    return 1 if issues else 0


if __name__ == "__main__":
    raise SystemExit(scan())
