"""Use Groq Free Plan with the existing OpenAI-compatible tool parser."""
import json
import os
import argparse
from getpass import getpass
import httpx
from check_deepseek import handle, request_body


def groq_body(question, *, demo=False):
    base = request_body(question)
    base["messages"][0]["content"] = (
        "你负责企业流动性和短期偿债分析。泛问偿债能力时，先查询流动比率，"
        "结论只覆盖短期流动性。公司和季度明确时直接调用一次工具，无需确认。"
        "缺公司或季度时只追问，不猜测。仅问长期偿债时说明工具局限，不查询。")
    base["tools"][0]["function"]["description"] = (
        "查询单家企业单季度流动比率，评估短期偿债能力。季度格式 YYYYQ1 至 YYYYQ4。")
    return {"model": "openai/gpt-oss-120b", "tool_choice": "required" if demo else "auto", "messages": base["messages"],
            "tools": base["tools"], "max_completion_tokens": 1024}


def report_body(body, first, result):
    local = result.get("local", {})
    if local.get("action") != "result" or local["memo"]["status"] == "check_data":
        return None
    call = first["choices"][0]["message"]["tool_calls"][0]
    messages = [
        {"role": "system", "content": (
            "根据工具返回的模拟数据写简短中文流动性分析草稿，金额单位万元。"
            "分为事实、局限、建议核查项。忠实引用公司、季度、两项金额、比率和状态。"
            "比率低于1仅触发人工复核，no_flag只表示未触发。不可推断趋势、原因、违约或审批结果。")},
        body["messages"][1],
        {"role": "assistant", "content": None, "tool_calls": [call]},
        {"role": "tool", "tool_call_id": call["id"], "content": json.dumps(local)},
    ]
    return {"model": body["model"], "messages": messages, "max_completion_tokens": 1024}


def send(key, body):
    r = httpx.post("https://api.groq.com/openai/v1/chat/completions",
                   headers={"Authorization": "Bearer " + key}, json=body, timeout=30)
    print("HTTP", r.status_code)
    if not r.is_success:
        raise SystemExit("请求失败，未切换到付费服务。")
    return r.json()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--report", action="store_true", help="将模拟结果回传 Groq 生成草稿")
    parser.add_argument("question", nargs="*", default=[])
    args = parser.parse_args()
    question = " ".join(args.question).strip()
    demo = not question
    if demo:
        question = "查询 A001 公司 2026Q2 的流动比率，分析短期偿债能力。"
    print(f"[Groq v3] {os.path.realpath(__file__)}", flush=True)
    print("tool_choice:", "required" if demo else "auto", flush=True)
    key = (os.getenv("GROQ_API_KEY") or getpass("Groq API Key (hidden): ")).strip()
    if not key.startswith("gsk_") or not key.isascii() or not key.isprintable():
        raise SystemExit("请使用 Groq 密钥")
    print("正在请求 Groq …", flush=True)
    try:
        body = groq_body(question, demo=demo)
        first = send(key, body)
        result = handle(first)
        print(json.dumps(result, ensure_ascii=False, indent=2), flush=True)
        if args.report:
            followup = report_body(body, first, result)
            if followup is None:
                reason = result.get("local", result).get("action")
                print(f"已跳过报告：{reason}。")
                return
            print("正在生成草稿 …", flush=True)
            choice = send(key, followup)["choices"][0]
            text = choice["message"].get("content")
            if choice["finish_reason"] != "stop" or not text:
                raise SystemExit("草稿不完整，请以上方本地结果为准。")
            print("模拟数据 · AI 草稿（未经人工核验）", text, sep="\n")
    except httpx.HTTPError as exc:
        raise SystemExit(type(exc).__name__) from None
    except (ValueError, KeyError, IndexError, TypeError, AttributeError):
        raise SystemExit("响应格式异常") from None


if __name__ == "__main__":
    main()
