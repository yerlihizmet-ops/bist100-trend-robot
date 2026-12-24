from dataclasses import dataclass
from datetime import datetime
from math import isfinite

from signal_levels import hesapla_seviyeler


@dataclass(frozen=True)
class Candle:
    timestamp: datetime
    open: float
    high: float
    low: float
    close: float
    volume: float


@dataclass(frozen=True)
class Signal:
    direction: str
    price: float
    rsi: float
    volume_ratio: float
    stop: float
    targets: tuple[float, float, float]
    candle_time: datetime


def _ema(values: list[float], period: int) -> list[float]:
    multiplier = 2 / (period + 1)
    result = [values[0]]
    for value in values[1:]:
        result.append((value - result[-1]) * multiplier + result[-1])
    return result


def _rsi(values: list[float], period: int = 14) -> list[float | None]:
    result: list[float | None] = [None] * len(values)
    if len(values) <= period:
        return result

    changes = [values[index] - values[index - 1] for index in range(1, len(values))]
    average_gain = sum(max(change, 0) for change in changes[:period]) / period
    average_loss = sum(max(-change, 0) for change in changes[:period]) / period

    def value() -> float:
        if average_loss == 0:
            return 100.0 if average_gain else 50.0
        relative_strength = average_gain / average_loss
        return 100 - 100 / (1 + relative_strength)

    result[period] = value()
    for index in range(period + 1, len(values)):
        change = changes[index - 1]
        average_gain = (average_gain * (period - 1) + max(change, 0)) / period
        average_loss = (average_loss * (period - 1) + max(-change, 0)) / period
        result[index] = value()
    return result


def analyze_candles(candles: list[Candle]) -> Signal | None:
    if len(candles) < 22:
        return None

    for candle in candles:
        values = (candle.open, candle.high, candle.low, candle.close, candle.volume)
        if not all(isfinite(value) for value in values):
            return None
        if candle.high < max(candle.open, candle.close) or candle.low > min(
            candle.open, candle.close
        ):
            return None

    closes = [candle.close for candle in candles]
    ema9 = _ema(closes, 9)
    ema21 = _ema(closes, 21)
    rsi_values = _rsi(closes)
    rsi = rsi_values[-1]
    if rsi is None:
        return None

    previous_candles = candles[-21:-1]
    current = candles[-1]
    average_volume = sum(candle.volume for candle in previous_candles) / 20
    if average_volume <= 0:
        return None
    volume_ratio = current.volume / average_volume
    resistance = max(candle.high for candle in previous_candles)
    support = min(candle.low for candle in previous_candles)

    buy = (
        ema9[-2] <= ema21[-2]
        and ema9[-1] > ema21[-1]
        and rsi > 50
        and volume_ratio >= 1.5
        and current.close > resistance
    )
    sell = (
        ema9[-2] >= ema21[-2]
        and ema9[-1] < ema21[-1]
        and rsi < 50
        and volume_ratio >= 1.5
        and current.close < support
    )
    if not buy and not sell:
        return None

    stop, target1, target2, target3 = hesapla_seviyeler(
        current.close,
        current.high,
        current.low,
        buy,
    )
    return Signal(
        direction="AL" if buy else "SAT",
        price=current.close,
        rsi=rsi,
        volume_ratio=volume_ratio,
        stop=stop,
        targets=(target1, target2, target3),
        candle_time=current.timestamp,
    )
