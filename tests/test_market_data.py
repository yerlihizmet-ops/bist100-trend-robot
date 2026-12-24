import unittest
from datetime import datetime
from zoneinfo import ZoneInfo

import pandas as pd

from main import _ticker_frame, completed_candles, is_market_open


class MarketDataTests(unittest.TestCase):
    def test_ticker_frame_handles_both_yfinance_multiindex_orders(self):
        fields = ["Open", "High", "Low", "Close", "Volume"]
        ticker_first = pd.DataFrame(
            [[1, 2, 0.5, 1.5, 100]],
            columns=pd.MultiIndex.from_product([["THYAO.IS"], fields]),
        )
        field_first = pd.DataFrame(
            [[1, 2, 0.5, 1.5, 100]],
            columns=pd.MultiIndex.from_product([fields, ["THYAO.IS"]]),
        )

        self.assertEqual(
            list(_ticker_frame(ticker_first, "THYAO.IS", ["THYAO.IS"]).columns),
            fields,
        )
        self.assertEqual(
            list(_ticker_frame(field_first, "THYAO.IS", ["THYAO.IS"]).columns),
            fields,
        )

    def test_incomplete_latest_candle_is_excluded(self):
        index = pd.date_range(
            "2026-01-05 10:00",
            periods=3,
            freq="5min",
            tz="Europe/Istanbul",
        )
        frame = pd.DataFrame(
            {
                "Open": [10, 11, 12],
                "High": [11, 12, 13],
                "Low": [9, 10, 11],
                "Close": [10.5, 11.5, 12.5],
                "Volume": [100, 110, 120],
            },
            index=index,
        )
        now = datetime(2026, 1, 5, 10, 12, tzinfo=ZoneInfo("Europe/Istanbul"))

        candles = completed_candles(frame, now)
        self.assertEqual(len(candles), 2)
        self.assertEqual(candles[-1].close, 11.5)

    def test_market_session_uses_istanbul_weekday_hours(self):
        self.assertTrue(
            is_market_open(datetime(2026, 1, 5, 10, 0, tzinfo=ZoneInfo("Europe/Istanbul")))
        )
        self.assertFalse(
            is_market_open(datetime(2026, 1, 5, 18, 0, tzinfo=ZoneInfo("Europe/Istanbul")))
        )
        self.assertFalse(
            is_market_open(datetime(2026, 1, 4, 12, 0, tzinfo=ZoneInfo("Europe/Istanbul")))
        )


if __name__ == "__main__":
    unittest.main()
