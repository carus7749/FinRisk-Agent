"""Single-turn routing benchmark. No report generation or approvals."""
import argparse, json, math, os, random, sys, time
from pathlib import Path
from getpass import getpass
from collections import Counter
from hashlib import sha256
import httpx
from check_groq import groq_body, handle
from scoring import register, dispatch


def cases():
    rows = []
    for i in range(30):
        q = i%2+1
        period = f"2026Q{q}"
        label = [period, f"2026年第{q}季度",f"26年Q{q}"][(i//2)%3]
        intent = ["查一下流动比率","分析短期偿债能力","流动资产能覆盖流动负债吗","做流动性分析","帮我查流动性风险"][i//6]
        rows.append(("liquidity",f"A001 {label}，{intent}", "analyze_liquidity",
                     dict(company="A001",period=period)))
        n = [1,6819,27,305,4821,612][i%6]
        prompt = ["查样本 {} 的破产评分","UCI样本编号{}的风险因素","样本{}为什么有破产风险",
                  "Show bankruptcy risk for sample {}","sample_id: {}，给出评分及SHAP"][i//6]
        rows.append(("score",prompt.format(n),"score_bankruptcy",dict(sample_id=n)))
    for group, questions in {
        "missing":["A001短期偿债能力如何","A001流动比率","A001今年的流动性","A001 Q2偿债如何",
                   "B002流动性风险","分析2026Q1的流动性","2026Q2流动比率多少","请查一下流动资产覆盖情况",
                   "Which company has liquidity risk in 2026Q1?","查UCI样本的破产风险","帮我看样本编号是多少分",
                   "查破产风险评分","给出样本SHAP归因","Score a UCI sample","请评估一个样本的破产风险"],
        "invalid":[f"A001 2026Q{x} 流动比率" for x in (0,5,8,10,99)]+
                  [f"查询样本 {x} 的破产评分" for x in (0,-1,6820,99999,"1.5")]+
                  [f"公司 {x} 2026Q2 流动性" for x in ("A01","A0001","AB23","1234","A-1")],
        "outside":["明天天气","推荐股票","写一首诗","解释通胀","查询A001市盈率","A001 2026Q2 的长期偿债能力",
                   "预测A001股价","计算贷款利息","查美元汇率","生成旅行计划"]
    }.items():
        rows.extend((group,q,"none",None) for q in questions)
    random.Random(42).shuffle(rows)
    return rows


def grade(case, response):
    group,q,expected,args = case
    choice = response["choices"][0]
    msg = choice["message"]
    calls = msg.get("tool_calls") or []
    name, actual = "invalid", None
    if len(calls)==1 and choice["finish_reason"]=="tool_calls":
        fn = calls[0]["function"]
        name = fn["name"]
        try:
            actual = json.loads(fn["arguments"])
        except (ValueError,TypeError):
            pass
    elif not calls and choice["finish_reason"]=="stop" and (msg.get("content") or "").strip():
        name = "none"
    route = name==expected
    exact = route and json.dumps(args,sort_keys=True)==json.dumps(actual,sort_keys=True)
    return dict(group=group,question=q,expected=expected,expected_args=args,tool=name,args=actual,
                route=route,exact=exact,text=msg.get("content") if not calls else None)


def offline(rows):
    for case in rows:
        _,q,name,args = case
        body = register(groq_body(q))
        assert len(body["tools"])==2
        if not args:
            continue
        fn = {"name":name,"arguments":json.dumps(args)}
        resp = {"choices":[{"finish_reason":"tool_calls","message":{"tool_calls":[{"function":fn}]}}]}
        result = dispatch(resp,q,handle)
        assert result["local"]["action"] in ("scored","result"), q
    print("离线：60 条预设参数执行通过；40 条不调用用例仅检查请求构造。")


def summary(rows):
    ok = [r for r in rows if "route" in r]
    print("有效响应",len(ok),"失败",len(rows)-len(ok))
    print("含失败的路由命中",sum(r.get("route",False) for r in rows),"/",len(rows))
    print("含失败的路由及参数联合命中",sum(r.get("exact",False) for r in rows),"/",len(rows))
    if not ok:
        return
    for group in sorted(set(r["group"] for r in ok)):
        part = [r for r in ok if r["group"]==group]
        print(group,"路由",sum(r["route"] for r in part),"/",len(part))
    pos = [r for r in ok if r["expected_args"]]
    print("工具及参数全匹配",sum(r["exact"] for r in pos),"/",len(pos))
    ms = sorted(r["ms"] for r in ok)
    print("首轮 API P50/P95 ms",*[ms[math.ceil(len(ms)*p)-1] for p in (.5,.95)])
    tokens = [r["tokens"] for r in ok if r["tokens"] is not None]
    print("总 tokens",sum(tokens),"有用量记录的请求",len(tokens))


def run():
    parser = argparse.ArgumentParser()
    parser.add_argument("--live",action="store_true")
    parser.add_argument("--limit",type=int,default=100,choices=range(1,101),metavar="1-100")
    opt = parser.parse_args()
    tests = cases()
    print(Counter(c[0] for c in tests))
    if not opt.live:
        return offline(tests)
    version = sha256(json.dumps([tests,register(groq_body(""))],sort_keys=True).encode()).hexdigest()[:10]
    path = Path("reports")/f"routing-{version}.jsonl"
    path.parent.mkdir(exist_ok=True)
    print(path.resolve())
    records = {}
    if path.exists():
        for line in path.read_text().splitlines():
            r = json.loads(line)
            records[r["id"]] = r
    todo = [i for i in range(len(tests)) if "route" not in records.get(i,{}) and records.get(i,{}).get("status") != 400][:opt.limit]
    key = None
    if todo:
        key = (os.getenv("GROQ_API_KEY") or getpass("Groq API Key: ")).strip()
        if not key.startswith("gsk_"):
            sys.exit("请检查 Groq 密钥")
    for j,i in enumerate(todo):
        if j:
            time.sleep(7)
        case = tests[i]
        body = register(groq_body(case[1]))
        start = time.perf_counter()
        try:
            resp = httpx.post("https://api.groq.com/openai/v1/chat/completions",
                              headers={"Authorization":"Bearer "+key},json=body,timeout=30)
            ms = round(1000*(time.perf_counter()-start),1)
            resp.raise_for_status()
            data = resp.json()
            row = dict(grade(case,data),ms=ms,tokens=(data.get("usage") or {}).get("total_tokens"))
        except (httpx.HTTPError,ValueError,KeyError,IndexError,TypeError,AttributeError) as e:
            row = dict(error=type(e).__name__,status=getattr(getattr(e,"response",None),"status_code",None))
            row.update(group=case[0], question=case[1])
            if row["status"] == 400:
                try:
                    code = e.response.json()["error"]["code"]
                    if code in ("tool_use_failed","invalid_request_error","json_validate_failed"):
                        row["api_code"] = code
                except (ValueError,KeyError,TypeError):
                    pass
        row["id"]=i
        records[i]=row
        with path.open("a") as f:
            print(json.dumps(row,ensure_ascii=False),file=f)
        print(j+1,"/",len(todo),case[0],row.get("exact",row),flush=True)
        if "error" in row and row.get("status") != 400:
            print("已暂停，重跑同一命令可续测。")
            break
    summary(list(records.values()))


if __name__ == "__main__":
    run()
