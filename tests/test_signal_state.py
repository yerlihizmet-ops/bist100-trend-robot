import json
import tempfile
import unittest
from pathlib import Path

from signal_state import load_state, save_state


class SignalStateTests(unittest.TestCase):
    def test_state_is_persisted_and_loaded(self):
        state = {"THYAO.IS": {"direction": "AL", "candle_time": "2026-12-24T10:00:00+03:00"}}
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "state" / "signals.json"
            save_state(path, state)
            self.assertEqual(load_state(path), state)

    def test_invalid_state_is_rejected_to_prevent_duplicate_alerts(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "signals.json"
            path.write_text(
                json.dumps({"THYAO.IS": {"direction": "UNKNOWN", "candle_time": "now"}}),
                encoding="utf-8",
            )
            with self.assertRaises(ValueError):
                load_state(path)


if __name__ == "__main__":
    unittest.main()
