import json
import os
from pathlib import Path


def load_state(path: str | Path) -> dict[str, dict[str, str]]:
    state_path = Path(path)
    if not state_path.exists():
        return {}

    with state_path.open(encoding="utf-8") as state_file:
        state = json.load(state_file)
    if not isinstance(state, dict):
        raise ValueError("Sinyal durumu JSON nesnesi olmali")
    for symbol, record in state.items():
        if (
            not isinstance(symbol, str)
            or not isinstance(record, dict)
            or record.get("direction") not in {"AL", "SAT"}
            or not isinstance(record.get("candle_time"), str)
        ):
            raise ValueError("Sinyal durumu gecersiz; tekrar bildirimi engelleme korunamiyor")
    return state


def save_state(path: str | Path, state: dict[str, dict[str, str]]) -> None:
    state_path = Path(path)
    state_path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = state_path.with_suffix(state_path.suffix + ".tmp")
    with temporary_path.open("w", encoding="utf-8") as state_file:
        json.dump(state, state_file, ensure_ascii=False, indent=2, sort_keys=True)
        state_file.write("\n")
    os.replace(temporary_path, state_path)
