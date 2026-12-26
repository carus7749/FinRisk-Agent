# FinRisk Agent

A local financial review workbench built with FastAPI, LangGraph, LightGBM and SQLite. It demonstrates tool routing, evidence checks and human approval. Switch between English and Chinese in the header. Live liquidity reviews retain the original Chinese model draft alongside the English summary.

**Try it without a key.** Open the quarterly analysis for A001, compare Q1 and Q2, then approve or reject the draft. Move the dashboard slider from 10% to 20% to see how the number of historical bankruptcy cases captured changes from 171 to 195. These two views use separate datasets.

## Product tour

![Quarterly review of synthetic company A001 with a pending approval](docs/liquidity.png)

| [Bankruptcy scoring](docs/scoring.png) | [Model performance](docs/dashboard.png) | [Filing lookup](docs/filings.png) |
| --- | --- | --- |
| ![SHAP contributions](docs/scoring.png) | ![Review budget and recall](docs/dashboard.png) | ![Microsoft FY2025 statement sources](docs/filings.png) |

## Workflow

```mermaid
flowchart TD
    A[Question or local selection] --> B{Validated tool request}
    B --> C[SQLite liquidity lookup]
    B --> D[Out-of-fold LightGBM score]
    C --> E[Quarter comparison]
    E --> F[Check generated fields if live]
    D --> G[TreeSHAP explanation]
    F --> H{Human review}
    G --> H
    H -->|Approve| I[Export report]
    H -->|Reject| J[Stop]
```

A separate filing search retrieves evidence from Microsoft's FY2025 annual report. There is no join between the simulated company, the anonymous UCI rows and Microsoft.

## Local setup

Run commands from the repository root with Python 3.13. LightGBM requires the OpenMP runtime (libomp on macOS or libgomp1 on Debian). The optional model downloader requires curl.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-web.txt
python -m unittest -v
python -m uvicorn web:app --host 127.0.0.1 --port 8765
```

Open [English](http://127.0.0.1:8765/en), [中文](http://127.0.0.1:8765/) or [API docs](http://127.0.0.1:8765/docs). The basic demo includes simulated liquidity, a precomputed dashboard and selected filing tables. Tests requiring downloaded artifacts skip until prepared.

### Optional data and models

Run before starting the server, or restart it after preparation.

```sh
python bankruptcy.py       # download UCI data, fit five folds, rebuild dashboard
python filings.py          # retrieve annual report and extract statement rows
python setup_neural.py     # fetch two ONNX models and verify SHA-256 hashes
python bench_search.py     # compare five retrieval strategies
python -m unittest -v
```

Set GROQ_API_KEY in the server environment only if using live routing or generated filing answers. Use synthetic prompts. Live requests send questions and relevant tool definitions, financial fields or retrieved excerpts to Groq. API quotas and charges may apply. Never commit keys.

### Docker Compose

Use a free local port 8765. Build from the repository root. The container runs as an unprivileged user. The host port binds to loopback.

```sh
docker compose up --build -d --wait
docker compose exec finrisk python -m unittest -v
# Optional: populate the named data volume
docker compose exec finrisk python bankruptcy.py
docker compose exec finrisk python filings.py
docker compose exec finrisk python setup_neural.py
docker compose restart finrisk
docker compose down
```

Only /app/data persists across container replacement. Regenerate metrics and HTML when rebuilding the benchmark. The workflow in .github/workflows/tests.yml builds the image, runs offline tests and checks service readiness. Local Compose configuration validation is separate from running the image.

## Evidence and evaluation

| Experiment | Observed result | Scope |
|---|---|---|
| Groq routing | 92/100 decisions correct, 57/60 exact tool and argument matches | First attempt, 5 prompt groups, 4 HTTP failures counted as misses |
| First response latency | P50 611 ms, P95 889 ms | 96 successful HTTP responses, excludes report generation |
| Six-field checks | 126/126 injected anomalies blocked, 0/6 valid controls blocked | Synthetic mutations of two examples |
| Bankruptcy ranking | LightGBM mean ROC-AUC 0.9378, AP 0.4494, KS 0.7498 | Stratified five-fold CV, seed 42 |
| Review budget | 171/220 positives in 685 reviewed rows, vs 166 for logistic regression | Highest scoring 10% of each fold rounded up |
| Filing search | BM25 section Hit@1 11/12 and Hit@3 12/12 | Small hand-selected development set |

- **Routing:** python agent_eval.py checks predefined local inputs. Add --live --limit 5 for a small Groq pilot or --live for up to 100 prompts. The runner resumes from reports/. It checks non-invocation for negative cases, not semantic correctness. Live outcomes can change.
- **Consistency:** python evaluate.py compares the original and revised validators. Narrative accuracy still requires human review.
- **Ranking:** see metrics.json. Logistic regression had higher mean KS (0.7595). No entity-grouped or out-of-time validation was possible using the supplied fields. Sample IDs are row positions. Scores are uncalibrated. SHAP contributions refer to raw margins.
- **Retrieval:** see retrieval_metrics.json for per-question ranks and timings. BM25, 64-dimensional SVD baseline, 384-dimensional MiniLM, reciprocal rank fusion and a cross-encoder reranking ten candidates were evaluated on 354 chunks. BM25 tied the baseline for top-1 hits and was faster. Chinese queries use a small terminology dictionary. Quote and number checks do not verify meaning or units. Online filing generation has only been tested with mocked responses.

## Entry points and limitations

- web.py and index.html serve the UI. portfolio.py owns the LangGraph review flow. CLI examples: python portfolio.py or python portfolio.py --sample 1 after training.
- Pending reviews use in-memory checkpoints with one server worker. Up to 32 drafts are retained for up to 30 minutes of eligibility. The demo has no user authentication or durable audit log. Do not expose it to the public internet or use it for lending decisions.
- check_*.py and diagnose.py are development probes outside the review workflow. The optional legacy check_interactions.py probe additionally needs google-genai.
- Generated models, original documents, credentials and local reports are excluded from version control.

## Data and model credits

- [Taiwanese Bankruptcy Prediction](https://archive.ics.uci.edu/dataset/572/taiwanese+bankruptcy+prediction), UCI Machine Learning Repository, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Historical Taiwan Economic Journal observations, 1999–2009. Derived fold statistics and aggregate distributions are included here.
- [Microsoft Annual Report 2025](https://www.microsoft.com/investor/reports/ar25/index.html). Selected line item values in USD millions are stored in msft_facts.json. Original narrative is fetched locally.
- Quantized ONNX models from [Xenova/all-MiniLM-L6-v2](https://huggingface.co/Xenova/all-MiniLM-L6-v2) and [Xenova/ms-marco-MiniLM-L-6-v2](https://huggingface.co/Xenova/ms-marco-MiniLM-L-6-v2). Weights are downloaded separately.
