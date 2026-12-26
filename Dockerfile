FROM python:3.13-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 curl ca-certificates \
    && rm -rf /var/lib/apt/lists/* && useradd -m -u 10001 analyst
WORKDIR /app
COPY requirements*.txt ./
RUN pip install --no-cache-dir -r requirements-web.txt
COPY --chown=analyst:analyst *.py *.json *.html neural.sha256 ./
RUN mkdir data && chown analyst:analyst data
USER analyst
EXPOSE 8765
HEALTHCHECK --interval=15s --timeout=5s --retries=4 CMD curl -fsS http://127.0.0.1:8765/config || exit 1
CMD ["python","-m","uvicorn","web:app","--host","0.0.0.0","--port","8765"]
