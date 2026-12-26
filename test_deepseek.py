import unittest
from check_deepseek import handle, NAME


def simulate(args, name=NAME):
    fn = {"name": name, "arguments": args}
    return handle({"choices": [{"finish_reason": "tool_calls",
                                "message": {"tool_calls": [{"function": fn}]}}]})


class DeepSeekTests(unittest.TestCase):
    def test_lookup(self):
        memo = simulate('{"company":"A001","period":"2026Q2"}')["local"]["memo"]
        self.assertEqual((memo["current_ratio"], memo["status"]), (0.8, "review_required"))

    def test_missing(self):
        self.assertEqual(simulate('{"company":"A001"}')["local"]["action"], "clarify")

    def test_unknown(self):
        self.assertEqual(simulate('{}', "unknown")["action"], "rejected")

    def test_invalid_json(self):
        self.assertEqual(simulate('{')["action"], "invalid_input")

    def test_text(self):
        result = handle({"choices":[{"finish_reason":"stop","message":{"content":"哪个季度？"}}]})
        self.assertEqual(result["action"], "no_tool_call")
