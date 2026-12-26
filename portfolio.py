"""Quarterly liquidity memo. Local demo or a live Groq tool call."""
import argparse
import json
import os
from getpass import getpass
from pathlib import Path
from time import perf_counter
from typing import TypedDict
from uuid import uuid4

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import StateGraph, START, END
from langgraph.types import Command, interrupt

from check_groq import groq_body, handle, report_body, send
from tool import call_tool
from scoring import register, score, dispatch, render
from verify import FORMAT, mismatches


class State(TypedDict, total=False):
    question: str
    sample: int
    query: dict
    body: dict
    first: dict
    result: dict
    draft: str
    decision: str
    report: str


def previous(period):
    year, quarter = int(period[:4]), int(period[-1])
    return f"{year}Q{quarter-1}" if quarter > 1 else f"{year-1}Q4"


def facts(m):
    capital = m["current_assets"] - m["current_liabilities"]
    return (f'{m["period"]} | 流动资产 {m["current_assets"]} 万元 | '
            f'流动负债 {m["current_liabilities"]} 万元 | '
            f'流动比率 {m["current_ratio"]:.2f} | 营运资本 {capital} 万元')


def compare(m):
    prior = call_tool(dict(company=m["company"], period=previous(m["period"]))).get("memo")
    lines = [f'{m["company"]} · 模拟流动性分析', facts(m)]
    if prior and prior["current_ratio"] is not None:
        change = m["current_ratio"] - prior["current_ratio"]
        lines.extend([facts(prior), f"流动比率环比变动 {change:+.2f}"])
    else:
        lines.append("上季缺少有效数据，跳过环比。")
    lines.append("低于演示阈值 1，需复核。" if m["status"] == "review_required"
                 else "未触发流动比率规则。")
    return "\n".join(lines)


def workflow(key=None, sender=send):
    def lookup(s):
        if "sample" in s:
            return {"result":{"local":score({"sample_id":s["sample"]})}}
        if key is None:
            args = s.get("query", {"company": "A001", "period": "2026Q2"})
            return {"result": {"local": call_tool(args)}}
        body = register(groq_body(s["question"]))
        first = sender(key, body)
        return {"first": first, "body": body, "result": dispatch(first, s["question"], handle)}

    def route(s):
        local = s["result"].get("local", {})
        if local.get("action") == "scored":
            return "draft"
        if local.get("action") != "result" or local["memo"]["status"] == "check_data":
            return END
        return "draft"

    def draft(s):
        if s["result"]["local"]["action"] == "scored":
            return {"draft": render(s["result"]["local"])}
        memo = s["result"]["local"]["memo"]
        text = compare(memo)
        if key is not None:
            req = report_body(s["body"], s["first"], s["result"])
            req["messages"][0]["content"] = "仅按工具返回的模拟数据写报告。"+FORMAT
            choice = sender(key, req)["choices"][0]
            content = choice["message"].get("content")
            if choice["finish_reason"] != "stop" or not content:
                raise ValueError("模型草稿不完整")
            errors = mismatches(content, memo)
            if errors:
                return {"decision": "blocked: " + ", ".join(errors)}
            text += "\n\n当季 AI 解读（六字段已核对，正文待复核）\n" + content
        return {"draft": text}

    def review(s):
        decision = interrupt(s["draft"])
        return {"decision": "approved" if decision == "approve" else "rejected"}

    def finish(s):
        if s.get("decision") != "approved":
            return {}
        return {"report": s["draft"]}

    graph = StateGraph(State)
    for name, node in [("lookup",lookup), ("draft",draft), ("review",review), ("finish",finish)]:
        graph.add_node(name, node)
    graph.add_edge(START, "lookup")
    graph.add_conditional_edges("lookup", route)
    graph.add_conditional_edges("draft", lambda s: "review" if "draft" in s else END)
    graph.add_edge("review", "finish")
    graph.add_edge("finish", END)
    return graph.compile(checkpointer=InMemorySaver())


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--sample", type=int)
    mode.add_argument("--live", metavar="QUESTION", help="向 Groq 发送模拟查询及当季结果")
    args = parser.parse_args()
    key = None
    if args.live:
        key = os.getenv("GROQ_API_KEY") or getpass("Groq API Key: ").strip()
        if not key.startswith("gsk_"):
            raise SystemExit("请检查 Groq 密钥")
    app = workflow(key)
    config = {"configurable": {"thread_id": uuid4().hex}}
    start = perf_counter()
    state = app.invoke({"sample": args.sample} if args.sample is not None else {"question": args.live or ""}, config)
    print(f"处理耗时 {(perf_counter()-start)*1000:.1f} ms（不含人工等待）")
    if "__interrupt__" not in state:
        print(json.dumps(state["result"], ensure_ascii=False))
        raise SystemExit(state.get("decision", "未生成草稿"))
    print("待复核\n" + state["draft"])
    decision = input("输入 approve 通过，其他输入驳回：").strip()
    state = app.invoke(Command(resume=decision), config)
    if "report" in state:
        path = Path("reports") / (config["configurable"]["thread_id"] + ".txt")
        path.parent.mkdir(exist_ok=True)
        path.write_text(state["report"], encoding="utf-8")
        print(path.resolve())
    print("已通过，模拟报告已生成。" if "report" in state else "已驳回，未生成报告。")
