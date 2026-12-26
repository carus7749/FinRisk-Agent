import unittest
from pydantic import ValidationError
from risk import Memo, analyze


class RiskTests(unittest.TestCase):
    def test_period_selection(self):
        self.assertEqual(analyze("A001", "2026Q1").current_ratio, 1.2)
        memo = analyze("A001", "2026Q2")
        self.assertEqual(memo.current_ratio, 0.8)
        self.assertEqual(memo.status, "review_required")

    def test_boundary(self):
        memo = Memo(company="C", period="2026Q2", current_assets=1, current_liabilities=1)
        self.assertEqual(memo.status, "no_flag")

    def test_zero(self):
        memo = analyze("B002", "2026Q2")
        self.assertIsNone(memo.current_ratio)
        self.assertEqual(memo.status, "check_data")

    def test_missing(self):
        with self.assertRaises(LookupError):
            analyze("A001", "2025Q4")

    def test_invalid_amount(self):
        with self.assertRaises(ValidationError):
            Memo(company="C", period="2026Q2", current_assets=-1, current_liabilities=1)
