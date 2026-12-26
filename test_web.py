import unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
from web import app

client = TestClient(app)


class WebTests(unittest.TestCase):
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
