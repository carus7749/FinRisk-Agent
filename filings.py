"""Microsoft FY2025. Extract labeled statement rows with explicit fiscal-year columns."""
import json
import re
from pathlib import Path

URL = "https://www.microsoft.com/investor/reports/ar25/index.html"
INDEX = Path(__file__).with_name("msft_facts.json")
TABLES = {
    "income-statements": {
        "Total revenue":"营业收入|总营收|营收|总收入|revenue",
        "Net income":"净利润|净利",
        "Operating income":"营业利润|经营利润",
        "Research and development":"研发费用|研发投入|研发支出|研发",
        "Gross margin":"毛利润|毛利",
        "Total cost of revenue":"营业成本|收入成本",
    },
    "balance-sheets":{
        "Total current assets":"流动资产|current assets",
        "Total current liabilities":"流动负债|current liabilities",
        "Total assets":"资产总额|总资产",
        "Total liabilities":"负债总额|总负债",
        "Cash and cash equivalents":"现金及现金等价物|现金和现金等价物",
        "Total cash, cash equivalents, and short-term investments":"现金及现金等价物和短期投资|现金及短期投资合计",
    },
    "cash-flows-statements":{
        "Net cash from operations":"经营活动现金流量净额|经营现金流|经营活动现金流|经营性现金流",
        "Additions to property and equipment":"购建固定资产|资本开支",
        "Common stock cash dividends paid":"普通股现金股利|支付股息",
    },
}


def build():
    from bs4 import BeautifulSoup
    import httpx
    path = Path("data/msft.html")
    if not path.exists():
        path.parent.mkdir(exist_ok=True)
        r = httpx.get(URL,timeout=60,follow_redirects=True)
        r.raise_for_status()
        path.write_bytes(r.content)
    soup = BeautifulSoup(path.read_bytes(),"html.parser")
    facts = []
    for section, labels in TABLES.items():
        table = soup.find(id=section).find_next("table")
        rows = [" ".join(" ".join(r.stripped_strings).split()) for r in table.select("tr")]
        header = " ".join(rows[:4])
        years = re.findall(r"\b202[345]\b",header)
        if "In millions" not in header or years not in (["2025","2024"],["2025","2024","2023"]):
            raise ValueError(header)
        for name,alias in labels.items():
            row, = [s for s in rows if s.startswith(name+" ") and s[len(name)+1] in "$0123456789("]
            amounts = row[len(name):].replace("$","").split()
            if len(amounts)!=len(years):
                raise ValueError(row)
            values = [int(a.replace(",","").replace("(","-").replace(")","")) for a in amounts]
            facts.append(dict(section=section,name=name,aliases=alias.split("|"),
                              values=dict(zip(years,values))))
    INDEX.write_text(json.dumps(facts,ensure_ascii=False,indent=2))


def answer(question):
    q = question.lower().strip()
    years = list(dict.fromkeys(re.findall(r"(?<!\d)(?:19|20)\d{2}(?!\d)",q)))
    if not years:
        return {"error":"请指定四位财年，例如 2025。"}
    if re.search(r"苹果|apple|谷歌|google|亚马逊|amazon|腾讯|英伟达|nvidia|季度|q[1-4]|预测|增速|同比|率|per share|ratio|growth|forecast|margin %",q):
        return {"error":"仅支持微软年度报表中的原始金额，暂不提供季度、预测或衍生指标。"}
    hits = []
    rest = q
    aliases = [(a.lower(),f) for f in json.loads(INDEX.read_text()) for a in [f["name"],*f["aliases"]]]
    for alias,f in sorted(aliases,key=lambda pair:-len(pair[0])):
        pattern = re.escape(alias) if not alias.isascii() else r"\b"+re.escape(alias)+r"\b"
        if re.search(pattern,rest):
            rest = re.sub(pattern," ",rest)
            if f not in hits:
                hits.append(f)
    rest = re.sub(r"微软|公司|财年|年度|年份|年报|年|金额|是多少|多少|为|的|是|和|及|与|请问|请查|查询|对比|比较|分别|微软公司|microsoft|msft|fy|what|was|the|in|and|for|compare|[0-9\s?？、，,。.:：]+","",rest)
    if not hits or rest:
        return {"error":"无法完整匹配问题。请仅输入财年和支持的科目，例如 2025 营收和净利润。"}
    results = []
    for f in hits:
        if any(y not in f["values"] for y in years):
            return {"error":"指定财年没有完整证据。资产负债表支持 2024–2025，其余两表支持 2023–2025。"}
        results.append(dict(label=f["aliases"][0],name=f["name"],section=f["section"],
                            url=URL+"#"+f["section"],values={y:f["values"][y] for y in years}))
    return {"evidence":results,"unit":"百万美元"}


if __name__ == "__main__":
    build()
