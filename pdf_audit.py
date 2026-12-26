"""Reconcile selected Microsoft FY2025 PDF rows with the HTML index."""
import hashlib
import json
import re
from pathlib import Path
from filings import INDEX, TABLES

URL = "https://www.annualreports.com/HostedData/AnnualReports/PDF/NASDAQ_MSFT_2025.pdf"
SHA = "e88c300dcc58dcc93a88fa4afc6bd7b2e63a2095c7a6479d49d57692e1d19a6d"
OUTPUT = INDEX.with_name("pdf_evidence.json")
PAGES = {"income-statements": (40, "INCOME STATEMENTS"),
         "balance-sheets": (42, "BALANCE SHEETS"),
         "cash-flows-statements": (43, "CASH FLOWS STATEMENTS")}


def extract(text, section):
    page, title = PAGES[section]
    lines = [" ".join(s.split()) for s in text.splitlines() if s.strip()]
    if title not in lines[:2] or not any(s.startswith("(In millions") for s in lines[:4]):
        raise ValueError(f"Unexpected statement or unit on page {page}")
    years = ["2025", "2024"] if section == "balance-sheets" else ["2025", "2024", "2023"]
    header = "June 30, " if section == "balance-sheets" else "Year Ended June 30, "
    if header + " ".join(years) not in lines[:5]:
        raise ValueError(f"Unexpected fiscal years on page {page}")
    rows = {}
    for name in TABLES[section]:
        matches = [s[len(name):].replace("$", "").split() for s in lines
                   if re.match(re.escape(name) + r" [$(0-9]", s)]
        if len(matches) != 1 or len(matches[0]) != len(years):
            raise ValueError(f"Ambiguous or missing cells for {name}")
        values = {}
        for year, raw in zip(years, matches[0]):
            if not re.fullmatch(r"(\()?\d{1,3}(?:,\d{3})*(?(1)\))", raw):
                raise ValueError(f"Unexpected amount {raw}")
            values[year] = int(raw.strip("()").replace(",", "")) * (-1 if raw.startswith("(") else 1)
        rows[name] = dict(page=page, values=values, section=section)
    return rows


def audit(path):
    from pypdf import PdfReader
    if hashlib.sha256(path.read_bytes()).hexdigest() != SHA:
        raise ValueError("PDF version mismatch")
    pdf = PdfReader(path)
    rows = {}
    for section, (page, _) in PAGES.items():
        rows.update(extract(pdf.pages[page-1].extract_text(extraction_mode="layout"), section))
    expected = {r["name"]:r["values"] for r in json.loads(INDEX.read_text())}
    if expected != {name:r["values"] for name,r in rows.items()}:
        raise ValueError("HTML/PDF mismatch. Inspect source rows before publishing.")
    return dict(sha256=SHA, rows=rows)


def attach(results):
    if not OUTPUT.is_file():
        return
    snapshot = json.loads(OUTPUT.read_text())
    if snapshot["sha256"] != SHA:
        return
    for item in results:
        row = snapshot["rows"].get(item["name"])
        if (row and row["section"] == item["section"]
                and all(row["values"].get(y) == v for y,v in item["values"].items())):
            item["pdf"] = dict(page=row["page"], url=URL+"#page="+str(row["page"]))


if __name__ == "__main__":
    import httpx
    path = Path("data/msft.pdf")
    if not path.exists():
        path.parent.mkdir(exist_ok=True)
        response = httpx.get(URL,timeout=60,follow_redirects=True)
        response.raise_for_status()
        if hashlib.sha256(response.content).hexdigest() != SHA:
            raise ValueError("Unexpected download")
        path.write_bytes(response.content)
    result = audit(path)
    OUTPUT.write_text(json.dumps(result,indent=2)+"\n")
    print(len(result["rows"]), "rows,", sum(len(r["values"]) for r in result["rows"].values()), "matching cells")
