import unittest
from datetime import datetime, timedelta

from signal_engine import Candle, analyze_candles


class SignalEngineTests(unittest.TestCase):
    def make_candles(self, closes, current_volume=2000):
        candles = []
        for index, close in enumerate(closes):
            is_last = index == len(closes) - 1
            candles.append(
                Candle(
                    timestamp=datetime(2026, 1, 1) + timedelta(minutes=5 * index),
                    open=close,
                    high=close + 0.2,
                    low=close - 0.2,
                    close=close,
                    volume=current_volume if is_last else 1000,
                )
            )
        return candles

    def test_buy_requires_crossover_rsi_volume_and_twenty_candle_breakout(self):
        closes = [100 - index * 0.15 for index in range(20)]
        closes += [97.15, 97.45, 97.8, 98.1, 102.5]
        signal = analyze_candles(self.make_candles(closes))

        self.assertIsNotNone(signal)
        self.assertEqual(signal.direction, "AL")
        self.assertGreater(signal.rsi, 50)
        self.assertEqual(signal.volume_ratio, 2)
        self.assertAlmostEqual(signal.stop, 102.3)
        self.assertAlmostEqual(signal.targets[0], 102.9)

    def test_sell_requires_downward_crossover_and_breakdown(self):
        closes = [100 + index * 0.15 for index in range(20)]
        closes += [102.5, 102.2, 101.8, 101.5, 99]
        candles = self.make_candles(closes)
        candles[-1] = Candle(
            timestamp=candles[-1].timestamp,
            open=99,
            high=100,
            low=98,
            close=99,
            volume=2000,
        )
        signal = analyze_candles(candles)

        self.assertIsNotNone(signal)
        self.assertEqual(signal.direction, "SAT")
        self.assertLess(signal.rsi, 50)
        self.assertEqual(signal.stop, 100)
        self.assertEqual(signal.targets, (97, 95, 93))

    def test_already_crossed_ema_does_not_count_as_fresh_crossover(self):
        closes = [90 + index * 0.2 for index in range(24)] + [100]
        self.assertIsNone(analyze_candles(self.make_candles(closes)))

    def test_volume_below_one_and_a_half_times_average_is_rejected(self):
        closes = [100 - index * 0.15 for index in range(20)]
        closes += [97.15, 97.45, 97.8, 98.1, 102.5]
        self.assertIsNone(analyze_candles(self.make_candles(closes, current_volume=1499)))

    def test_missing_breakout_is_rejected(self):
        closes = [100 - index * 0.15 for index in range(20)]
        closes += [97.15, 97.45, 97.8, 98.1, 99.5]
        self.assertIsNone(analyze_candles(self.make_candles(closes)))

    def test_insufficient_history_is_rejected(self):
        self.assertIsNone(analyze_candles(self.make_candles([100] * 21)))


if __name__ == "__main__":
    unittest.main()
