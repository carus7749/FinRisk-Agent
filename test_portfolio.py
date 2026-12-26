from test_report import FACTS
import json
import unittest
from unittest.mock import Mock
from portfolio import workflow, previous, Command

CFG = {"configurable": {"thread_id": "test"}}


def response(company, period):
    fn = {"name":"analyze_liquidity", "arguments":json.dumps(dict(company=company, period=period))}
    return {"choices":[{"finish_reason":"tool_calls","message":{"tool_calls":[
        {"type":"function","id":"call1","function":fn}]}}]}


class FlowTests(unittest.TestCase):
    def test_approve(self):
        app = workflow()
        first = app.invoke({"question":""}, CFG)
        self.assertIn("__interrupt__", first)
        self.assertNotIn("report", first)
        self.assertIn("-0.40", first["draft"])
        self.assertIn("-20 万元", first["draft"])
        end = app.invoke(Command(resume="approve"), CFG)
        self.assertEqual(end["report"], first["draft"])

    def test_reject(self):
        app = workflow()
        app.invoke({"question":""}, CFG)
        end = app.invoke(Command(resume="reject"), CFG)
        self.assertNotIn("report", end)
        self.assertEqual(end["decision"], "rejected")

    def test_no_repeat(self):
        sender = Mock(side_effect=[response("A001","2026Q2"),
            {"choices":[{"finish_reason":"stop","message":{"content":FACTS+"\n草稿"}}]}])
        app = workflow("fake", sender)
        app.invoke({"question":"A001 2026Q2"}, CFG)
        end = app.invoke(Command(resume="approve"), CFG)
        self.assertIn("草稿", end["report"])
        self.assertEqual(sender.call_count, 2)

    def test_fail_closed(self):
        for company in ("B002","A999"):
            sender = Mock(return_value=response(company,"2026Q2"))
            end = workflow("fake",sender).invoke({"question":"模拟"},CFG)
            self.assertNotIn("draft", end)
            self.assertNotIn("report", end)
            self.assertEqual(sender.call_count, 1)

    def test_rollover(self):
        self.assertEqual(previous("2026Q1"), "2025Q4")

    def test_block_mismatch(self):
        sender = Mock(side_effect=[response("A001","2026Q2"),
            {"choices":[{"finish_reason":"stop","message":{"content":FACTS.replace("0.80","1.80")}}]}])
        end = workflow("fake", sender).invoke({"question":"A001 2026Q2"}, CFG)
        self.assertNotIn("report", end)
        self.assertNotIn("__interrupt__", end)
        self.assertIn("流动比率",end["decision"])
