from time import perf_counter
import json
from pathlib import Path
from statistics import median
from neural import MODES,retrieve
from eval_retrieval import CASES

if __name__=="__main__":
    report={}
    for mode in MODES:
        retrieve(next(iter(CASES)),mode)
        rows=[]
        for q,target in CASES.items():
            t=perf_counter()
            docs=retrieve(q,mode)
            ms=round((perf_counter()-t)*1000,3)
            rank=next((i for i,d in enumerate(docs,1) if d["section"]==target),0)
            rows.append(dict(question=q,target=target,rank=rank,ms=ms,ids=[d["id"] for d in docs]))
        result=dict(hit1=sum(r["rank"]==1 for r in rows),hit3=sum(bool(r["rank"]) for r in rows),
                    mrr3=round(sum(1/r["rank"] for r in rows if r["rank"])/len(rows),4),
                    p50_ms=median(r["ms"] for r in rows))
        print(mode,result,flush=True)
        report[mode]=dict(**result,rows=rows)
    Path("retrieval_metrics.json").write_text(json.dumps(report,ensure_ascii=False,indent=2))
