"""Build a static, aggregate-only evaluation panel after training."""
import json
import sqlite3
from pathlib import Path
from contextlib import closing


def aggregate():
    metrics = json.loads(Path("metrics.json").read_text())
    with closing(sqlite3.connect("file:data/scores.db?mode=ro", uri=True)) as db:
        rows = db.execute("SELECT fold,rank,score,label FROM scores ORDER BY fold,rank").fetchall()
    bins = [[0,0] for _ in range(10)]
    folds = {}
    for fold,rank,score,label in rows:
        labels = folds.setdefault(fold,[])
        if rank != len(labels)+1 or not 0<=score<=1 or label not in (0,1):
            raise ValueError("Invalid ranking")
        labels.append(label)
        bucket = bins[min(int(score*10),9)]
        bucket[0]+=1
        bucket[1]+=label
    budgets = []
    for pct in range(1,101):
        counts = [(len(v)*pct+99)//100 for v in folds.values()]
        hits = sum(sum(v[:n]) for v,n in zip(folds.values(),counts))
        budgets.append([sum(counts),hits])
    if budgets[9]!=[metrics["lightgbm"]["reviewed"],metrics["lightgbm"]["hits"]] or budgets[-1]!=[6819,220]:
        raise ValueError("Mismatched scores and metrics")
    return dict(bins=bins,budgets=budgets,models={k:v["mean"] for k,v in metrics.items()})


def build():
    page = Path("index.html")
    before,rest = page.read_text().split("/*DATA*/")
    _,after = rest.split("/*ENDDATA*/")
    page.write_text(before+"/*DATA*/"+json.dumps(aggregate())+"/*ENDDATA*/"+after)


if __name__ == "__main__":
    build()
