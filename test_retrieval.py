import unittest
import json
from pathlib import Path
from retrieval import grounded,search


@unittest.skipUnless(Path("data/msft.html").exists(),"run filings.py")
class RetrievalTests(unittest.TestCase):
    def test_reject(self):
        self.assertFalse(search("苹果公司2025年商誉"))
        self.assertFalse(search("天气"))

    def test_verified(self):
        doc=search("折旧")[0]
        def run(quote, answer):
            item=dict(quote=quote,answer=answer,source=doc["id"])
            return grounded("折旧","fake",lambda *_:{"choices":[{"finish_reason":"stop",
                "message":{"content":json.dumps(item)}}]})
        self.assertIn("answer",run(doc["text"],"披露折旧费用"))
        self.assertNotIn("answer",run(doc["text"],"折旧费用为9999999美元"))
        self.assertNotIn("answer",run("this quote was never included in the annual report","无"))

    def test_offline(self):
        r=grounded("为什么有效税率下降？")
        self.assertNotIn("answer",r)
        self.assertEqual(r["evidence"][0]["section"],"income-taxes")
