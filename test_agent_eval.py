import unittest
from agent_eval import cases, grade


class RoutingTests(unittest.TestCase):
    def test_unique(self):
        self.assertEqual(len(set(c[1] for c in cases())),100)

    def test_wrong_id(self):
        case = ("score","样本1","score_bankruptcy",{"sample_id":1})
        fn = {"name":case[2],"arguments":'{"sample_id":2}'}
        result = grade(case,{"choices":[{"finish_reason":"tool_calls","message":{"tool_calls":[{"function":fn}]}}]})
        self.assertTrue(result["route"])
        self.assertFalse(result["exact"])

    def test_no_call(self):
        case = ("outside","天气","none",None)
        for text,expected in [("",False),("无法查询天气",True)]:
            result = grade(case,{"choices":[{"finish_reason":"stop","message":{"content":text}}]})
            self.assertEqual(result["route"],expected)

    def test_resume_after_bad_request(self):
        import agent_eval as a
        from unittest.mock import patch
        from tempfile import TemporaryDirectory
        from contextlib import redirect_stdout
        import io
        with TemporaryDirectory() as tmp, patch.object(a,"Path",return_value=a.Path(tmp)), patch.object(
                a.sys,"argv",["agent_eval.py","--live","--limit","1"]),patch.dict(
                a.os.environ,GROQ_API_KEY="gsk_mock"),redirect_stdout(io.StringIO()):
            req = a.httpx.Request("POST","https://example.org")
            with patch.object(a.httpx,"post",return_value=a.httpx.Response(400,request=req)) as post:
                a.run()
                a.run()
                self.assertNotEqual(post.call_args_list[0].kwargs["json"],post.call_args_list[1].kwargs["json"])
