import unittest
from unittest.mock import patch
from tool import call_tool


class ToolTests(unittest.TestCase):
    def test_clarify_before_query(self):
        with patch("tool.analyze") as lookup:
            for period in ({}, {"period": "2026Q5"}):
                result = call_tool({"company": "A001", **period})
                self.assertEqual(result["action"], "clarify")
            lookup.assert_not_called()

    def test_no_override(self):
        result = call_tool(dict(company="A001", period="2026Q2", status="no_flag"))
        self.assertEqual(result["action"], "invalid_input")

    def test_missing_record(self):
        self.assertEqual(call_tool(dict(company="A001", period="2026Q3"))["action"], "not_found")

    def test_valid(self):
        result = call_tool(dict(company="A001", period="2026Q2"))
        self.assertEqual(result["memo"]["status"], "review_required")
