"""One model discovery request, then at most one generation request."""
from getpass import getpass
import httpx

ROOT = "https://generativelanguage.googleapis.com/v1beta/models"
CANDIDATES = ("gemini-helium", "gemini-4-hydrogen", "gemini-2.5-flash")


def read(response):
    print("HTTP", response.status_code)
    try:
        data = response.json()
    except ValueError:
        print("非 JSON 响应", "HTML" if "html" in response.headers.get("content-type","") else "其他格式")
        return {}
    if not isinstance(data, dict):
        return {}
    if response.is_success:
        return data
    error = data.get("error")
    if isinstance(error, dict):
        print("JSON error")
        for tag in ("UNAVAILABLE", "PERMISSION_DENIED", "RESOURCE_EXHAUSTED",
                    "INVALID_ARGUMENT", "NOT_FOUND", "API_KEY_INVALID",
                    "SERVICE_DISABLED", "API_KEY_SERVICE_BLOCKED"):
            if tag in str(error):
                print(tag)
        msg = str(error.get("message","")).lower()
        for hint in ("overloaded", "high demand", "capacity", "proxy", "upstream", "location"):
            if hint in msg:
                print(hint)
    else:
        print("其他 JSON 格式")
    return {}


def run(client):
    print("1. 查询模型列表 …", flush=True)
    data = read(client.get(ROOT, params={"pageSize": 100}))
    if not data:
        return False
    models = {m["name"] for m in data.get("models", [])
              if "generateContent" in m.get("supportedGenerationMethods", [])}
    for name in CANDIDATES:
        if "models/" + name in models:
            print("2. generateContent", name, flush=True)
            body = {"contents": [{"parts": [{"text": "Reply with only FINRISK_OK"}]}]}
            result = read(client.post(ROOT + "/" + name + ":generateContent", json=body))
            if "FINRISK_OK" in str(result.get("candidates", [])):
                print("FINRISK_OK")
                return True
            if result:
                print("未检测到预期文本")
            return False
    print("当前页没有匹配的 generateContent 候选模型")
    return False


if __name__ == "__main__":
    key = getpass("Gemini API Key (hidden): ").strip()
    if not key or not key.isascii() or not key.isprintable():
        raise SystemExit("请检查密钥输入")
    try:
        with httpx.Client(headers={"x-goog-api-key": key}, timeout=15) as client:
            if not run(client):
                raise SystemExit(1)
    except httpx.HTTPError as exc:
        raise SystemExit(type(exc).__name__) from None
