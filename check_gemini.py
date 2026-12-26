"""Bounded generateContent retries. No arguments runs the smoke test."""
import json
import sys
from time import sleep
from getpass import getpass

import httpx

from diagnose import ROOT, read
from tool import Query, call_tool

NAME = "analyze_liquidity"
URL = ROOT + "/gemini-helium:generateContent"


def request_body(question):
    body = {"contents": [{"role": "user", "parts": [
        {"text": question or "Reply with only FINRISK_OK"}]}]}
    if question:
        body["tools"] = [{"functionDeclarations": [{
            "name": NAME,
            "description": "查询一家模拟企业一个季度的流动比率，季度格式 YYYYQ1 至 YYYYQ4。",
            "parametersJsonSchema": Query.model_json_schema(),
        }]}]
        body["systemInstruction"] = {"parts": [{"text":
            "公司和季度明确时调用工具一次。缺信息时仅追问，不猜测，不自行计算。"}]}
    return body


def handle(data, question):
    candidates = data.get("candidates") or []
    if not candidates or candidates[0].get("finishReason") not in (None, "STOP"):
        return {"action": "no_complete_response"}
    parts = candidates[0].get("content", {}).get("parts", [])
    calls = [p["functionCall"] for p in parts if "functionCall" in p]
    if not calls:
        text = "".join(p.get("text", "") for p in parts if not p.get("thought"))
        return {"action": "no_tool_call", "text": text}
    if not question or len(calls) != 1 or calls[0].get("name") != NAME:
        return {"action": "rejected"}
    args = calls[0].get("args")
    if not isinstance(args, dict):
        return {"action": "invalid_input"}
    return {"functionCall": calls[0], "local": call_tool(args)}


def generate(key, question):
    body = request_body(question)
    for attempt, delay in enumerate((3, 6, 12, 0), start=1):
        print(f"正在请求 gemini-helium ({attempt}/4) …", flush=True)
        response = httpx.post(URL, headers={"x-goog-api-key": key},
                              json=body, timeout=20)
        if response.status_code != 503 or not delay:
            return read(response)
        print(f"HTTP 503，{delay} 秒后自动重试 …", flush=True)
        sleep(delay)


if __name__ == "__main__":
    question = " ".join(sys.argv[1:]).strip()
    key = getpass("Gemini API Key (hidden): ").strip()
    if not key or not key.isascii() or not key.isprintable():
        raise SystemExit("请检查密钥输入")
    try:
        data = generate(key, question)
    except httpx.HTTPError as exc:
        raise SystemExit(type(exc).__name__) from None
    if not data:
        raise SystemExit(1)
    result = handle(data, question)
    if question:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    elif result.get("text", "").strip() == "FINRISK_OK":
        print("FINRISK_OK")
    else:
        raise SystemExit("未收到预期响应")
