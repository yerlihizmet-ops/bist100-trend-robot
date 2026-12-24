import json
import re
from datetime import date
from pathlib import Path


EXPECTED_SYMBOL_COUNT = 100
SYMBOL_PATTERN = re.compile(r"^[A-Z0-9]{2,6}\.IS$")


def load_universe(path: str | Path) -> dict:
    with Path(path).open(encoding="utf-8") as universe_file:
        universe = json.load(universe_file)

    as_of = date.fromisoformat(universe["as_of"])
    symbols = universe["symbols"]
    source = universe["source"]
    if not isinstance(symbols, list) or len(symbols) != EXPECTED_SYMBOL_COUNT:
        raise ValueError(f"BIST 100 listesi tam {EXPECTED_SYMBOL_COUNT} sembol olmali")
    if len(set(symbols)) != EXPECTED_SYMBOL_COUNT:
        raise ValueError("BIST 100 listesinde tekrar eden sembol var")
    if not all(isinstance(symbol, str) and SYMBOL_PATTERN.fullmatch(symbol) for symbol in symbols):
        raise ValueError("BIST 100 listesinde gecersiz Yahoo Finance sembolu var")
    if not isinstance(source, str) or not source.startswith("https://"):
        raise ValueError("BIST 100 liste kaynagi HTTPS URL olmali")

    return {
        "as_of": as_of,
        "source": source,
        "symbols": symbols,
    }
