import unittest
from pathlib import Path
from unittest.mock import Mock
from portfolio import workflow, Command
from scoring import score, dispatch

FIRST = {"choices":[{"finish_reason":"tool_calls","message":{"tool_calls":[
    {"function":{"name":"score_bankruptcy","arguments":'{"sample_id":1}'}}]}}]}


class ScoringTests(unittest.TestCase):
    def test_mismatch(self):
        for q in ["样本 2", "A001", "样本1和样本2"]:
            self.assertEqual(dispatch(FIRST,q,None)["action"], "confirm_sample_id")

    def test_bounds(self):
        for i in [0,6820,"1",True]:
            self.assertEqual(score({"sample_id":i})["action"],"invalid_input")

    @unittest.skipUnless(Path("data/names.json").exists(),"run bankruptcy.py first")
    def test_review(self):
        sender = Mock(return_value=FIRST)
        app = workflow("fake",sender)
        cfg = {"configurable":{"thread_id":"sample"}}
        state = app.invoke({"question":"请分析样本 1 的破产风险"},cfg)
        self.assertIn("__interrupt__", state)
        self.assertNotIn("report",state)
        self.assertNotIn("label",state["result"]["local"])
        self.assertEqual(len(sender.call_args.args[1]["tools"]),2)
        end = app.invoke(Command(resume="approve"),cfg)
        self.assertIn("SHAP",end["report"])
        self.assertEqual(sender.call_count,1)
