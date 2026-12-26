"""Paired, offline mutation benchmark. No model calls."""
from collections import Counter
from test_report import mismatches as old
from verify import mismatches
from risk import analyze


def samples():
    for q,assets,ratio,status,desc in [
        ("2026Q1",120,"1.20","no_flag","未触发"),
        ("2026Q2",80,"0.80","review_required","需人工复核")]:
        memo = analyze("A001",q)
        facts = [f"公司：A001",f"期间：{q}",f"流动资产：{assets}万元",
                 "流动负债：100万元",f"流动比率：{ratio}",f"状态：{status}（{desc}）"]
        for prefix in ("- ", "* ", ""):
            def render(lines):
                return "\n".join(prefix+x for x in lines)
            yield memo, "clean", render(facts)
            for i,wrong in enumerate(["A002","2025Q4","90万元","110万元","0.90","check_data"]):
                copy = facts.copy()
                copy[i] = facts[i].split("：")[0]+"："+wrong
                yield memo,"wrong",render(copy)
                yield memo,"missing",render(facts[:i]+facts[i+1:])
                yield memo,"duplicate",render(facts+[facts[i]])
            for i in (2,3):
                copy = facts.copy()
                copy[i] = copy[i].replace("万元","元")
                yield memo,"unit",render(copy)
            yield memo,"contradiction",render(facts[:-1]+[f"状态：{status}（已批准）"])


if __name__ == "__main__":
    for name in ("old","new"):
        counts = Counter()
        for m,kind,text in samples():
            errors = old(text,m) if name=="old" else mismatches(text,m.model_dump())
            counts[kind, bool(errors)] += 1
        print(name,counts)
