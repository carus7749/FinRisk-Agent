"""One reference clause per development question, no LLM calls."""
import json
from policy import lookup

CASES = [
    ("Who signs off on a bank's stress test programme?", "4.10.5"),
    ("What if funds cannot cross national borders during a crisis?", "4.10.4"),
    ("How should a lender size provisions against pledged property?", "4.5.4"),
    ("How should we supervise advances to connected parties?", "3.8.2"),
    ("Can connected debtors share an exposure cap?", "3.7.1"),
    ("How can regional lending be diversified?", "3.7.2"),
    ("Should we revise a borrower's ceiling during a recession?", "3.7.3"),
    ("Which signals reveal deterioration of a single facility?", "4.3.1"),
    ("How do auditors check adherence to credit policy?", "4.4.1"),
    ("Do contingent exposures need a grade?", "4.5.1"),
    ("How do bank ratings correspond to supervisory categories?", "4.5.3"),
    ("Which process detects distressed accounts before default?", "4.6.1"),
    ("Who approves the stress testing policy?", "4.10.5"),
    ("压力测试情景涉及哪些国家风险？", "4.10.4"),
    ("What is the role of collateral in estimating recovery?", "4.5.4"),
    ("关联方贷款如何处理？", "3.8.2"),
    ("How are exposure limits set for linked borrowers?", "3.7.1"),
    ("行业集中度和限额", "3.7.2"),
    ("When should changes in economic conditions affect credit limits?", "3.7.3"),
    ("Which indicators track individual credit condition?", "4.3.1"),
    ("Which reviews check lending compliance?", "4.4.1"),
    ("表外风险如何分类？", "4.5.1"),
    ("内部评级如何映射？", "4.5.3"),
    ("How to spot problem loans early?", "4.6.1"),
]


def evaluate(mode):
    rows = []
    for q, gold in CASES:
        hits = [d["section"] for d in lookup(q,mode)]
        rows.append(dict(query=q,gold=gold,hits=hits,rank=hits.index(gold)+1 if gold in hits else None))
    ranks = [r["rank"] for r in rows if r["rank"]]
    return dict(hit1=ranks.count(1), hit3=len(ranks), n=len(rows),
                mrr3=round(sum(1/r for r in ranks)/len(rows),4), rows=rows)


if __name__ == "__main__":
    print(json.dumps({m:evaluate(m) for m in ("bm25","dense","hybrid","rerank")},
                     indent=2,ensure_ascii=False))
