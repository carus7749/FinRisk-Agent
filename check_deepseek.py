"""Single-turn DeepSeek tool call with local SQL execution."""
import json
import os
import sys
from getpass import getpass
from time import monotonic

import httpx

from tool import Query, call_tool

NAME = "analyze_liquidity"


def request_body(question):
    return {
        "model": "deepseek-flash",
        "thinking": {"type": "disabled"},
        "max_tokens": 256,
        "messages": [
            {"role": "system", "content": "仅查一家企业一个季度的流动性。信息齐全时调用一次工具，缺信息只追问。不得猜测或自行计算。"},
            {"role": "user", "content": question},
        ],
        "tools": [{"type": "function", "function": {
            "name": NAME,
            "description": "查询模拟企业的流动比率，季度格式示例 2026Q2。",
            "parameters": Query.model_json_schema(),
        }}],
    }


def handle(data):
    choice = data["choices"][0]
    msg = choice["message"]
    calls = msg.get("tool_calls") or []
    if not calls and choice["finish_reason"] == "stop":
        return {"action": "no_tool_call", "text": msg.get("content")}
    if choice["finish_reason"] != "tool_calls" or len(calls) != 1:
        return {"action": "rejected"}
    fn = calls[0]["function"]
    if fn["name"] != NAME:
        return {"action": "rejected"}
    try:
        args = json.loads(fn["arguments"])
    except (ValueError, TypeError):
        return {"action": "invalid_input"}
    if not isinstance(args, dict):
        return {"action": "invalid_input"}
    return {"tool": NAME, "args": args, "local": call_tool(args)}


def main():
    question = " ".join(sys.argv[1:]).strip() or "帮我分析一下A001公司2026年第二季度的偿债能力"
    key = (os.getenv("DEEPSEEK_API_KEY") or getpass("DeepSeek API Key (hidden): ")).strip()
    if not key.startswith("sk-") or not key.isascii() or not key.isprintable():
        raise SystemExit("请使用 DeepSeek 开放平台的 sk- 密钥。")
    print("正在请求 deepseek-flash …", flush=True)
    start = monotonic()
    try:
        response = httpx.post("https://api.deepseek.com/chat/completions",
                              headers={"Authorization": "Bearer " + key},
                              json=request_body(question), timeout=30)
    except httpx.HTTPError as exc:
        raise SystemExit(f"{type(exc).__name__}，未自动重试。") from None
    print(f"HTTP {response.status_code} · {monotonic()-start:.1f}s")
    if not response.is_success:
        raise SystemExit({401: "请检查 DeepSeek 密钥", 402: "请检查 API 余额",
                          429: "请求限流，稍后再试"}.get(response.status_code, "请求失败"))
    try:
        result = handle(response.json())
    except (ValueError, TypeError, KeyError, IndexError, AttributeError):
        raise SystemExit("响应格式异常") from None
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
