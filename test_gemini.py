import unittest
from check_gemini import NAME, handle, request_body


def simulate(*parts):
    return handle({"candidates": [{"content": {"parts": parts}}]}, "模拟查询")


class GeminiTests(unittest.TestCase):
    def test_schema(self):
        declaration = request_body("查询")["tools"][0]["functionDeclarations"][0]
        self.assertEqual(declaration["parametersJsonSchema"]["required"], ["company", "period"])

    def test_execution(self):
        call = {"name": NAME, "args": {"company": "A001", "period": "2026Q2"}}
        result = simulate({"functionCall": call})
        self.assertEqual(result["local"]["memo"]["current_ratio"], 0.8)

    def test_reject(self):
        self.assertEqual(simulate({"functionCall": {"name": "other"}})["action"], "rejected")

    def test_question(self):
        self.assertEqual(simulate({"text": "哪个季度？"})["action"], "no_tool_call")

    def test_retry_limits(self):
        from unittest.mock import patch
        import httpx
        from check_gemini import generate

        for codes, waits in [([503, 200], [3]), ([503]*4, [3, 6, 12]), ([403], [])]:
            with patch("check_gemini.httpx.post") as post, patch("check_gemini.sleep") as sleep:
                post.side_effect = [httpx.Response(c, json={"ok": True}) for c in codes]
                result = generate("dummy", "查询")
                self.assertEqual(bool(result), codes[-1] == 200)
                self.assertEqual(post.call_count, len(codes))
                self.assertEqual([c.args[0] for c in sleep.call_args_list], waits)
