import unittest

from signal_levels import hesapla_seviyeler


class SignalLevelsTests(unittest.TestCase):
    def test_buy_levels_use_signal_candle_low_and_range(self):
        self.assertEqual(
            hesapla_seviyeler(300.0, 301.5, 298.5, al=True),
            (298.5, 303.0, 306.0, 309.0),
        )

    def test_sell_levels_use_signal_candle_high_and_range(self):
        self.assertEqual(
            hesapla_seviyeler(299.0, 301.0, 298.0, al=False),
            (301.0, 296.0, 293.0, 290.0),
        )

    def test_zero_length_candle_is_rejected(self):
        with self.assertRaises(ValueError):
            hesapla_seviyeler(300.0, 300.0, 300.0, al=True)


if __name__ == "__main__":
    unittest.main()
