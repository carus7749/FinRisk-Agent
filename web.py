"""Single-user localhost workbench. No API key is sent to the browser."""
import os
from pathlib import Path
from threading import Lock
from time import monotonic
from typing import Literal
from uuid import uuid4
import httpx
from fastapi import FastAPI, HTTPException, Request
from language import english_page, english_draft
from fastapi.responses import HTMLResponse, FileResponse, PlainTextResponse
from starlette.middleware.trustedhost import TrustedHostMiddleware
from pydantic import BaseModel, Field
from portfolio import workflow, Command, previous
from tool import call_tool

app = FastAPI(title="FinRisk Agent")
app.add_middleware(TrustedHostMiddleware,allowed_hosts=["localhost","127.0.0.1","testserver"])
pending = {}
lock = Lock()


class Input(BaseModel, extra="forbid"):
    mode: Literal["liquidity","score","live"]
    company: str = Field(default="A001",pattern="^[A-Z][0-9]{3}$")
    period: str = Field(default="2026Q2",pattern="^[0-9]{4}Q[1-4]$")
    sample: int = Field(default=1,ge=1,le=6819)
    question: str = Field(default="",max_length=500)


class Review(BaseModel):
    decision: Literal["approve","reject"]


@app.middleware("http")
async def origin(request: Request, call_next):
    if request.method == "POST" and request.headers.get("origin") not in (
        None, "http://"+request.headers["host"]):
        return PlainTextResponse("Local only",403)
    return await call_next(request)


@app.get("/")
def index():
    return FileResponse(Path(__file__).with_name("index.html"))


@app.get("/en",response_class=HTMLResponse)
def english():
    return english_page()


@app.get("/config")
def config():
    return {"online":bool(os.getenv("GROQ_API_KEY"))}


@app.post("/analysis")
def analyze(q: Input, lang: str="zh"):
    key = None
    if q.mode == "live":
        key = os.getenv("GROQ_API_KEY")
        if not key or not q.question.strip():
            raise HTTPException(400,"请配置 Groq 密钥并输入问题")
        inputs = {"question":q.question}
    elif q.mode == "score":
        inputs = {"sample":q.sample}
    else:
        inputs = {"query":dict(company=q.company,period=q.period)}
    token = uuid4().hex
    cfg = {"configurable":{"thread_id":token}}
    graph = workflow(key)
    try:
        state = graph.invoke(inputs,cfg)
    except (SystemExit,httpx.HTTPError,ValueError,KeyError,IndexError) as exc:
        raise HTTPException(502,"请求失败或模型返回格式异常") from exc
    result = state["result"]
    local = result.get("local",result)
    if "__interrupt__" not in state:
        reason = state.get("decision") or local.get("question") or local.get("text")
        messages = {"not_found":"该企业在本季度没有记录","result":"流动负债为零，无法计算",
                    "run_bankruptcy_py_first":"请先运行 python bankruptcy.py"}
        raise HTTPException(409,reason or messages.get(local["action"],local["action"]))
    prior = None
    if "memo" in local:
        m = local["memo"]
        prior = call_tool(dict(company=m["company"],period=previous(m["period"]))).get("memo")
    draft = state["draft"]
    if lang=="en":
        english_text = english_draft(local,prior)
        if q.mode=="live" and "memo" in local:
            english_text += "\n\nOriginal model draft (Chinese)\n"+draft
        draft = english_text
    with lock:
        pending[token] = (monotonic(),graph,cfg,draft)
        while len(pending)>32:
            pending.pop(next(iter(pending)))
    return dict(id=token,draft=draft,local=local,prior=prior)


@app.post("/review/{token}")
def review(token:str, q:Review):
    with lock:
        item = pending.pop(token,None)
    if not item or monotonic()-item[0]>1800:
        raise HTTPException(409,"记录已处理或过期，请重新分析")
    _,graph,cfg,draft = item
    end = graph.invoke(Command(resume=q.decision),cfg)
    return {"decision":end["decision"],"report":draft if "report" in end else None}


class FilingQuery(BaseModel):
    question: str = Field(min_length=1,max_length=200)


@app.post("/filing")
def filing(query:FilingQuery):
    from filings import answer
    from pdf_audit import attach
    result = answer(query.question)
    attach(result.get("evidence", []))
    return result


class SearchQuery(FilingQuery):
    generate: bool = False
    mode: Literal["bm25","dense","hybrid","rerank","baseline"] = "bm25"


@app.post("/research")
def research(query:SearchQuery,lang:str="zh"):
    from retrieval import grounded
    key = os.getenv("GROQ_API_KEY") if query.generate else None
    if query.generate and not key:
        raise HTTPException(400,"未配置 Groq 密钥")
    try:
        return grounded(query.question,key,mode=query.mode,lang=lang)
    except FileNotFoundError:
        raise HTTPException(409,"请先运行 python filings.py 与 python setup_neural.py 准备数据")
    except (SystemExit,httpx.HTTPError):
        return dict(grounded(query.question,mode=query.mode),notice="模型请求失败，已保留本地检索结果。")


@app.get("/benchmark")
def benchmark():
    import json
    data = json.loads(Path("retrieval_metrics.json").read_text())
    return {k:{field:value for field,value in v.items() if field!="rows"} for k,v in data.items()}


class PolicyQuery(FilingQuery):
    mode: Literal["bm25","dense","hybrid","rerank"] = "bm25"


@app.post("/policy")
def policy_notes(query: PolicyQuery):
    from policy import lookup
    try:
        return {"type":"research_notes", "evidence":lookup(query.question,query.mode)}
    except FileNotFoundError:
        raise HTTPException(409,"Run python setup_neural.py or select BM25.")
