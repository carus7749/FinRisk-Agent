import unittest
from pathlib import Path
import json
from dashboard import aggregate


class DashboardTests(unittest.TestCase):
    def test_budget(self):
        data = json.loads(Path("index.html").read_text().split("/*DATA*/")[1].split("/*ENDDATA*/")[0])
        self.assertEqual(data["budgets"][9],[685,171])
        self.assertEqual(data["budgets"][19],[1365,195])
        self.assertEqual(data["budgets"][-1],[6819,220])
        self.assertEqual([sum(col) for col in zip(*data["bins"])],[6819,220])
        for col in zip(*data["budgets"]):
            self.assertEqual(list(col),sorted(col))

    @unittest.skipUnless(Path("data/scores.db").exists(),"requires regenerated scores")
    def test_snapshot(self):
        self.assertIn(json.dumps(aggregate()),Path("index.html").read_text())
