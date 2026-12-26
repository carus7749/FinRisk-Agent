"""Only the held-out fold model may score an anonymous UCI row."""
import json
import math
import sqlite3
import re
from contextlib import closing
from pathlib import Path
from pydantic import BaseModel, Field, ValidationError

class Sample(BaseModel, strict=True, extra="forbid"):
    sample_id: int = Field(ge=1, le=6819)


def register(body):
    body["messages"][0]["content"] += (
        "另支持按明确的 UCI 匿名样本编号查询破产风险，使用 score_bankruptcy，"
        "不需要季度。不能把公司编号转为样本编号。未给样本编号时追问。")
    body["tools"].append({"type":"function","function":{
        "name":"score_bankruptcy","description":"按 UCI 样本编号查询折外破产风险评分和 SHAP 贡献",
        "parameters": Sample.model_json_schema()}})
    return body


def score(args):
    try:
        i = Sample.model_validate(args).sample_id
    except ValidationError:
        return {"action":"invalid_input"}
    if not Path("data/names.json").exists():
        return {"action":"run_bankruptcy_py_first"}
    import lightgbm as lgb
    import numpy as np
    with closing(sqlite3.connect("file:data/scores.db?mode=ro", uri=True)) as db:
        row = db.execute("""SELECT fold,score,rank,vector FROM scores JOIN features USING(sample_id)
                            WHERE sample_id=?""",(i,)).fetchone()
    if not row:
        return {"action":"not_found"}
    fold, ref, rank, vector = row
    names = json.loads(Path("data/names.json").read_text())
    model = lgb.Booster(model_file=f"data/fold{fold}.txt")
    x = np.array([json.loads(vector)])
    prob = float(model.predict(x,num_threads=1)[0])
    c = model.predict(x,pred_contrib=True,num_threads=1)[0]
    if not math.isclose(prob, ref,abs_tol=1e-9) or not math.isclose(
            c.sum(), math.log(prob/(1-prob)),abs_tol=1e-7):
        return {"action":"inconsistent_model"}
    top = np.argsort(-np.abs(c[:-1]))[:3]
    return {"action":"scored","sample_id":i,"fold":fold,"score":prob,"rank":rank,
            "top":[(names[j],float(c[j])) for j in top]}


def dispatch(first, question, fallback):
    choice = first["choices"][0]
    calls = choice["message"].get("tool_calls") or []
    if len(calls)!=1 or calls[0]["function"]["name"]!="score_bankruptcy":
        return fallback(first)
    fn = calls[0]["function"]
    try:
        args = json.loads(fn["arguments"])
    except (ValueError,TypeError):
        return {"action":"invalid_input"}
    ids = re.findall(r"(?:样本(?:编号)?|sample(?:_id)?)\s*[:：#]?\s*([0-9]+)(?![0-9])",question,re.I)
    if (choice["finish_reason"]!="tool_calls" or not isinstance(args,dict)
            or ids != [str(args.get("sample_id"))]):
        return {"action":"confirm_sample_id"}
    return {"tool":fn["name"],"local":score(args)}


def render(m):
    lines = [f'UCI 样本 {m["sample_id"]} · 折外评分 {m["score"]:.4f} · 第 {m["fold"]} 折内排名 {m["rank"]}',
             "SHAP 对原始对数几率的贡献（正值推高评分，负值降低评分）"]
    lines.extend(f"{name}: {v:+.4f}" for name,v in m["top"])
    return "\n".join(lines+["历史匿名样本，评分未经校准。贡献不代表因果关系。"])
