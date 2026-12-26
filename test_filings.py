import unittest
from filings import answer


class FilingTests(unittest.TestCase):
    def test_income(self):
        rows = answer("微软 2025 年营收和净利润是多少？")["evidence"]
        self.assertEqual({r["name"]:r["values"]["2025"] for r in rows},
                         {"Net income":101832,"Total revenue":281724})

    def test_cashflow(self):
        self.assertEqual(answer("2024 和 2025 经营现金流")["evidence"][0]["values"],
                         {"2024":118548,"2025":136162})
        self.assertEqual(answer("2025 购建固定资产")["evidence"][0]["values"]["2025"],-64551)

    def test_distinct_rows(self):
        for item,value in [("总负债",275524),("现金及现金等价物",30242),("现金及短期投资合计",94565)]:
            self.assertEqual(answer("2025 "+item)["evidence"][0]["values"]["2025"],value)

    def test_reject(self):
        for q in ["苹果2025营收","2023总资产","净利润","2025毛利率","2026营收","2025营收和库存"]:
            self.assertIn("error",answer(q))
