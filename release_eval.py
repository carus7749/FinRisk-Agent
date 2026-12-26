"""Run frozen retrieval queries and exercise the production citation gate offline."""
import hashlib
import json
from pathlib import Path
from unittest.mock import patch

from policy import lookup
from retrieval import grounded


def benchmark(mode, cases):
    rows = []
    for gold, question in cases:
        hits = [d["section"] for d in lookup(question, mode)]
        rank = hits.index(gold)+1 if gold in hits else None
        rows.append(dict(question=question, gold=gold, hits=hits, rank=rank))
    ranks = [r["rank"] for r in rows if r["rank"]]
    n = sum(gold is not None for gold,_ in cases)
    negative = [r for r in rows if r["gold"] is None]
    return dict(n=n, hit1=ranks.count(1), hit3=len(ranks),
                mrr3=round(sum(1/r for r in ranks)/n,4),
                unsupported=len(negative), abstained=sum(not r["hits"] for r in negative),
                rows=rows)


def gate_cases():
    # Fictional one-claim responses. Each mutation changes one evidence property.
    for metric, amount in [("Revenue",12),("Operating income",17),
                           ("Net income",23),("Cash flow",39)]:
        quote = f"{metric} rose by {amount} million dollars during the quarter."
        base = dict(answer=f"{metric} increased by {amount} million dollars.",
                    source="S1", quote=quote)
        variants = {
            "supported": {},
            "missing_source": {"source":"S2"},
            "invented_quote": {"quote":quote.replace("quarter","year")},
            "wrong_number": {"answer":base["answer"].replace(str(amount),"999")},
            "reversed_trend": {"answer":base["answer"].replace("increased","decreased")},
            "wrong_scale": {"answer":base["answer"].replace("million","billion")},
            "wrong_entity": {"answer":f"Inventory increased by {amount} million dollars."},
        }
        for kind, changes in variants.items():
            yield kind, quote, base | changes


def audit_gate(legacy=False):
    rows = []
    for kind, quote, item in gate_cases():
        docs = [dict(id="S1",text=quote)]
        response = {"choices":[{"finish_reason":"stop","message":{"content":json.dumps(item)}}]}
        from claim_checks import compatible
        check = (lambda *_: True) if legacy else compatible
        with patch("neural.retrieve",return_value=docs), patch("retrieval.compatible",check):
            result = grounded("What changed?",key="offline",sender=lambda *_:response,lang="en")
        rows.append(dict(kind=kind, evidence=quote, candidate=item, supported=kind=="supported",
                         accepted="answer" in result))
    accepted = [r for r in rows if r["accepted"]]
    return dict(accepted=len(accepted), supported_accepted=sum(r["supported"] for r in accepted),
                unsupported_blocked=sum(not r["accepted"] and not r["supported"] for r in rows),
                unsupported=sum(not r["supported"] for r in rows), rows=rows)


def run():
    raw = Path("holdout.json").read_bytes()
    cases = json.loads(raw)
    return dict(sha256=hashlib.sha256(raw).hexdigest(),
                retrieval={m:benchmark(m,cases) for m in ("bm25","dense","hybrid","rerank")},
                original_gate=audit_gate(True), simulated_gate=audit_gate())


if __name__ == "__main__":
    print(json.dumps(run(),ensure_ascii=False,indent=2))
