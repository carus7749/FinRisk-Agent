import unittest
from pathlib import Path
from fastapi.testclient import TestClient
from web import app
from policy import lookup, URL


class PolicyTests(unittest.TestCase):
    def test_source(self):
        client = TestClient(app)
        r = client.post("/policy", json={"question":"压力测试由谁批准？"}).json()
        self.assertEqual(r["type"], "research_notes")
        self.assertEqual(r["evidence"][0]["section"], "4.10.5")
        self.assertTrue(all(d["url"] == URL for d in r["evidence"]))
        self.assertEqual(client.post("/policy",json={"question":"abc","mode":"fake"}).status_code,422)

    def test_clause(self):
        self.assertEqual(len(lookup("4.5.1","bm25")),1)
        for q in ("4.5.9","weather today","微软营收"):
            self.assertFalse(lookup(q,"bm25"))

    @unittest.skipUnless(Path("data/neural/encoder-model_quantized.onnx").exists(),"need MiniLM")
    def test_zero_overlap(self):
        q = "How should a lender size provisions against pledged property?"
        self.assertFalse(lookup(q,"bm25"))
        self.assertEqual(lookup(q,"hybrid")[0]["section"],"4.5.4")
        for other in ("weather today","stock prices","Who is president","How to bake bread",
                      "What is Microsoft revenue","MAS licensing rules"):
            self.assertFalse(lookup(other,"hybrid"))
