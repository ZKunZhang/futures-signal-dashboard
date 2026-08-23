import unittest

from futures_indicator import Bar, calculate


class IndicatorTest(unittest.TestCase):
    def test_uptrend_eventually_produces_long(self):
        bars = [Bar(str(i), i + 99, i + 101, i + 98, i + 100, 1000) for i in range(100)]
        rows = calculate(bars, fast=5, slow=10, rsi_period=5, atr_period=5, channel=5)
        self.assertEqual(rows[-1].signal, "LONG")
        self.assertLess(rows[-1].stop_reference, rows[-1].bar.close)

    def test_downtrend_eventually_produces_short(self):
        bars = [Bar(str(i), 201 - i, 202 - i, 199 - i, 200 - i, 1000) for i in range(100)]
        rows = calculate(bars, fast=5, slow=10, rsi_period=5, atr_period=5, channel=5)
        self.assertEqual(rows[-1].signal, "SHORT")
        self.assertGreater(rows[-1].stop_reference, rows[-1].bar.close)

    def test_rejects_invalid_period_order(self):
        with self.assertRaises(ValueError):
            calculate([], fast=20, slow=10)


if __name__ == "__main__":
    unittest.main()
