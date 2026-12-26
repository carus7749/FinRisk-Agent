import unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
from web import app

client = TestClient(app)


class WebTests(unittest.TestCase):
    def test_english_review(self):
        self.assertIn('href="/en"', client.get("/").text)
        self.assertIn("Risk workbench", client.get("/en").text)
        case = client.post("/analysis?lang=en", json={"mode":"liquidity"}).json()
        self.assertIn("Current ratio: 0.80", case["draft"])
        result = client.post("/review/"+case["id"], json={"decision":"approve"})
        self.assertEqual(result.json()["report"], case["draft"])

    def test_approve_once(self):
        draft = client.post("/analysis",json={"mode":"liquidity"}).json()
        self.assertNotIn("report",draft)
        url = "/review/"+draft["id"]
        self.assertEqual(client.post(url,json={"decision":"approve"}).json()["report"],draft["draft"])
        self.assertEqual(client.post(url,json={"decision":"approve"}).status_code,409)

    def test_reject(self):
        draft = client.post("/analysis",json={"mode":"liquidity","period":"2026Q1"}).json()
        self.assertIsNone(draft["prior"])
        self.assertIsNone(client.post("/review/"+draft["id"],json={"decision":"reject"}).json()["report"])

    def test_zero(self):
        self.assertEqual(client.post("/analysis",json={"mode":"liquidity","company":"B002"}).status_code,409)

    def test_key(self):
        with patch.dict("os.environ",{"GROQ_API_KEY":""}):
            self.assertEqual(client.post("/analysis",json={"mode":"live","question":"test"}).status_code,400)
