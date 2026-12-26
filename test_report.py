"""Offline check for the six labeled lines in the observed Groq draft."""
from decimal import Decimal
import re
import unittest
from risk import analyze

FACTS = """- 公司：A001
- 期间：2026Q2
- 流动资产：80 万元
- 流动负债：100 万元
- 流动比率：0.80
- 状态：review_required（需人工复核）"""


def mismatches(text, memo):
    expected = {"公司": memo.company, "期间": memo.period,
                "流动资产": f"{memo.current_assets}万元",
                "流动负债": f"{memo.current_liabilities}万元",
                "流动比率": str(memo.current_ratio), "状态": memo.status}
    errors = []
    for label, value in expected.items():
        matches = re.findall(rf"(?m)^- *{label}[：:](.*)$", text)
        if len(matches) != 1:
            errors.append(label)
            continue
        actual = "".join(matches[0].split())
        if label == "状态":
            actual = actual.split("（")[0]
        if label == "流动比率" and re.fullmatch(r"[0-9]+(?:\.[0-9]+)?", actual):
            if Decimal(actual) == Decimal(value):
                continue
        if actual != value:
            errors.append(label)
    return errors


class ReportTests(unittest.TestCase):
    def test_observed(self):
        self.assertEqual(mismatches(FACTS, analyze("A001", "2026Q2")), [])

    def test_wrong_values(self):
        altered = FACTS.replace("80 万元", "80元").replace("0.80", "1.20")
        self.assertEqual(mismatches(altered, analyze("A001", "2026Q2")), ["流动资产", "流动比率"])
