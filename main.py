
import os
from datetime import datetime

import pandas as pd
import requests
import yfinance as yf

from signal_levels import hesapla_seviyeler


TOKEN = os.getenv("TELEGRAM_TOKEN")
CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")

HISSELER = [
    "THYAO.IS",
    "ASELS.IS",
    "TUPRS.IS",
    "BIMAS.IS",
    "AKBNK.IS",
    "GARAN.IS",
    "ISCTR.IS",
    "EREGL.IS",
    "KCHOL.IS",
    "SAHOL.IS",
]


def telegram(mesaj):
    if not TOKEN or not CHAT_ID:
        raise RuntimeError("TELEGRAM_TOKEN veya TELEGRAM_CHAT_ID tanimli degil")

    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    response = requests.post(
        url,
        data={"chat_id": CHAT_ID, "text": mesaj},
        timeout=15,
    )
    response.raise_for_status()


def tara(hisse):
    veri = yf.download(
        hisse,
        period="5d",
        interval="5m",
        progress=False,
        auto_adjust=False,
    )

    if veri.empty or len(veri) < 30:
        return

    if isinstance(veri.columns, pd.MultiIndex):
        veri.columns = veri.columns.get_level_values(0)

    veri = veri.dropna()
    veri["EMA9"] = veri["Close"].ewm(span=9).mean()
    veri["EMA21"] = veri["Close"].ewm(span=21).mean()

    delta = veri["Close"].diff()
    gain = delta.clip(lower=0).rolling(14).mean()
    loss = -delta.clip(upper=0).rolling(14).mean()
    rs = gain / loss.replace(0, float("nan"))
    veri["RSI"] = 100 - (100 / (1 + rs))
    veri["HACIM"] = veri["Volume"].shift(1).rolling(20).mean()

    son = veri.iloc[-1]
    onceki = veri.iloc[-2]
    direnç = veri["High"].iloc[-21:-1].max()
    destek = veri["Low"].iloc[-21:-1].min()
    hacim_ok = son["Volume"] >= son["HACIM"] * 1.5

    al = (
        son["Close"] > direnç
        and onceki["Close"] <= direnç
        and son["EMA9"] > son["EMA21"]
        and son["RSI"] > 50
        and hacim_ok
    )
    sat = (
        son["Close"] < destek
        and onceki["Close"] >= destek
        and son["EMA9"] < son["EMA21"]
        and son["RSI"] < 50
        and hacim_ok
    )

    if al or sat:
        yon = "AL 🟢" if al else "SAT 🔴"
        stop, t1, t2, t3 = hesapla_seviyeler(
            son["Close"],
            son["High"],
            son["Low"],
            al,
        )
        mesaj = (
            "BIST 100 TREND SİNYALİ\n"
            f"Hisse: {hisse}\n"
            f"Sinyal: {yon}\n"
            f"Fiyat: {son['Close']:.2f}\n"
            f"Stop: {stop:.2f}\n"
            f"T1: {t1:.2f} | T2: {t2:.2f} | T3: {t3:.2f}\n"
            f"RSI: {son['RSI']:.1f}\n"
            f"Hacim: {son['Volume'] / son['HACIM']:.2f}x\n"
            f"Zaman: {datetime.now()}"
        )
        telegram(mesaj)


def main():
    if not TOKEN or not CHAT_ID:
        print("TELEGRAM_TOKEN veya TELEGRAM_CHAT_ID tanimli degil")
        return 2

    for hisse in HISSELER:
        try:
            tara(hisse)
        except Exception as hata:
            print(hisse, hata)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
