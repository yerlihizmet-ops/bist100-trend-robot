import json
import tempfile
import unittest
from pathlib import Path

from universe import EXPECTED_SYMBOL_COUNT, load_universe


class UniverseTests(unittest.TestCase):
    def test_repository_universe_contains_one_hundred_unique_tickers(self):
        path = Path(__file__).resolve().parents[1] / "bist100_tickers.json"
        universe = load_universe(path)

        self.assertEqual(len(universe["symbols"]), EXPECTED_SYMBOL_COUNT)
        self.assertEqual(len(set(universe["symbols"])), EXPECTED_SYMBOL_COUNT)
        self.assertEqual(universe["as_of"].isoformat(), "2026-07-01")

    def test_wrong_universe_size_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "universe.json"
            path.write_text(
                json.dumps(
                    {
                        "as_of": "2026-07-01",
                        "source": "https://example.com/source",
                        "symbols": ["THYAO.IS"],
                    }
                ),
                encoding="utf-8",
            )
            with self.assertRaises(ValueError):
                load_universe(path)


if __name__ == "__main__":
    unittest.main()
