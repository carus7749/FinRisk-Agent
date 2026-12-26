import unittest
from pathlib import Path
import json
from fastapi.testclient import TestClient
from web import app
from pdf_audit import attach, audit, extract, OUTPUT
from filings import INDEX


class PdfTests(unittest.TestCase):
    def test_all_rows(self):
        items = json.loads(INDEX.read_text())
        attach(items)
        self.assertEqual(sum(len(i["values"]) for i in items if "pdf" in i), 39)
        r = TestClient(app).post("/filing",json={"question":"2025 资本开支"}).json()["evidence"][0]
        self.assertEqual(r["values"]["2025"], -64551)
        self.assertTrue(r["pdf"]["url"].endswith("#page=43"))

    def test_mismatch(self):
        item = json.loads(INDEX.read_text())[0]
        item["values"]["2025"] += 1
        attach([item])
        self.assertNotIn("pdf", item)

    def test_parser(self):
        text = """CASH FLOWS STATEMENTS
(In millions)
Year Ended June 30, 2025 2024 2023
Net cash from operations $ 1,200 200 300
Additions to property and equipment (200) (100) (50)
Common stock cash dividends paid (50) (40) (30)"""
        section = "cash-flows-statements"
        self.assertEqual(extract(text,section)["Common stock cash dividends paid"]["values"]["2024"],-40)
        for wrong in [text.replace("2024","2021"),text.replace("millions","billions"),
                      text.replace("(100)",""),text.replace("(100)","(100"),text+"\n"+text]:
            with self.assertRaises(ValueError):
                extract(wrong,section)

    @unittest.skipUnless(Path("data/msft.pdf").exists(),"run pdf_audit.py")
    def test_archive(self):
        self.assertEqual(audit(Path("data/msft.pdf")),json.loads(OUTPUT.read_text()))
