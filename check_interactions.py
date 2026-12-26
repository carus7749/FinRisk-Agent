"""Manual connectivity check for a personal Free Tier project."""
from getpass import getpass
from time import monotonic, sleep


def probe(client):
    for model in ("gemini-helium", "gemini-4-hydrogen"):
        print(f"正在请求 {model} …", flush=True)
        start = monotonic()
        try:
            response = client.interactions.create(
                timeout=15.0, model=model, input="Reply with only FINRISK_OK."
            )
        except Exception as exc:
            code = getattr(exc, "status_code", None) or getattr(exc, "code", None)
            print(f"{model}: {type(exc).__name__}, code={code} ({monotonic()-start:.1f}s)")
            if code == 503 and model == "gemini-helium":
                print("服务暂不可用，2 秒后尝试备用模型。", flush=True)
                sleep(2)
                continue
            return False
        print(f"{model} 已响应 ({monotonic()-start:.1f}s)")
        print(response.output_text)
        return True


if __name__ == "__main__":
    from google import genai
    from google.genai import types

    key = getpass("Gemini API Key (hidden): ").strip()
    if not key:
        raise SystemExit("No key entered.")
    options = types.HttpOptions(retry_options=types.HttpRetryOptions(attempts=1))
    with genai.Client(api_key=key, http_options=options) as client:
        if not probe(client):
            raise SystemExit(1)
