import unittest
from decimal import Decimal

from fee import calculate_fee


class FeeTests(unittest.TestCase):
    def test_expected_practical_examples(self):
        cases = {
            "10.00": "2.00",
            "50.00": "2.00",
            "66.67": "2.00",
            "100.00": "3.00",
            "1000.00": "30.00",
        }
        for amount, expected in cases.items():
            with self.subTest(amount=amount):
                self.assertEqual(calculate_fee(Decimal(amount)), Decimal(expected))

    def test_rounds_fee_to_cents_half_up(self):
        self.assertEqual(calculate_fee(Decimal("100.17")), Decimal("3.01"))

    def test_rejects_non_finite_amount(self):
        with self.assertRaises(ValueError):
            calculate_fee(Decimal("NaN"))


if __name__ == "__main__":
    unittest.main()
