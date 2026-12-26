import unittest
from check_groq import groq_body, handle


class GroqTests(unittest.TestCase):
    def test_liquidity_replay(self):
        body = groq_body("帮我分析一下A001公司2026年第二季度的偿债能力")
        self.assertEqual(body["tools"][0]["function"]["name"], "analyze_liquidity")
        # Reconstruct the model call from the observed CLI output, offline.
        fn = {"name": "analyze_liquidity",
              "arguments": '{"company":"A001","period":"2026Q2"}'}
        result = handle({"choices": [{"finish_reason": "tool_calls",
                                      "message": {"tool_calls": [{"function": fn}]}}]})
        memo = result["local"]["memo"]
        self.assertEqual((memo["current_assets"], memo["current_liabilities"]), (80, 100))
        self.assertEqual((memo["current_ratio"], memo["status"]), (0.8, "review_required"))

    def test_report(self):
        from check_groq import report_body
        import json
        body = groq_body("模拟")
        for company, period, expected in [("A001","2026Q1", True), ("A001","2026Q2", True),
                                          ("A999","2025Q3", False), ("B002","2026Q2", False)]:
            fn = {"name":"analyze_liquidity", "arguments":json.dumps(dict(company=company, period=period))}
            call = {"id":"call_x","type":"function","function":fn}
            first = {"choices":[{"finish_reason":"tool_calls","message":{"tool_calls":[call]}}]}
            result = handle(first)
            followup = report_body(body, first, result)
            self.assertEqual(followup is not None, expected)
            if expected:
                last = followup["messages"][-1]
                self.assertEqual(last["tool_call_id"], "call_x")
                self.assertEqual(json.loads(last["content"]), result["local"])
                self.assertNotIn("tools", followup)
        self.assertIsNone(report_body(body, {}, {"action":"no_tool_call"}))

    def test_demo_and_free_question(self):
        self.assertEqual(groq_body("A001 2026Q2 流动比率", demo=True)["tool_choice"], "required")
        self.assertEqual(groq_body("A001有没有风险")["tool_choice"], "auto")

    def test_report_cli(self):
        from unittest.mock import patch
        from contextlib import redirect_stdout
        from io import StringIO
        import httpx
        from check_groq import main
        call = {"id":"abc", "type":"function", "function":{
            "name":"analyze_liquidity","arguments":'{"company":"A001","period":"2026Q2"}'}}
        responses = [httpx.Response(200,json={"choices":[choice]}) for choice in [
            {"finish_reason":"tool_calls","message":{"tool_calls":[call]}},
            {"finish_reason":"stop","message":{"content":"模拟报告 0.8"}}]]
        out = StringIO()
        with patch("sys.argv", ["check_groq.py","--report"]), patch.dict(
                "os.environ", GROQ_API_KEY="gsk_mock"), patch(
                "httpx.post", side_effect=responses) as post, redirect_stdout(out):
            main()
        first, second = post.call_args_list
        self.assertEqual(first.kwargs["json"]["tool_choice"], "required")
        self.assertEqual(second.kwargs["json"]["messages"][-1]["tool_call_id"], "abc")
        self.assertIn("模拟报告 0.8", out.getvalue())
