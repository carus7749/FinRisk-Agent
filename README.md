# FinRisk Agent

A local financial review workbench built with FastAPI, LangGraph, LightGBM and SQLite. It demonstrates tool routing, evidence checks and human approval. Switch between English and Chinese in the header. Live liquidity reviews retain the original Chinese model draft alongside the English summary.

**Try it without a key.** Open the quarterly analysis for A001, compare Q1 and Q2, then approve or reject the draft. Move the dashboard slider from 10% to 20% to see how the number of historical bankruptcy cases captured changes from 171 to 195. These two views use separate datasets.

[Three-minute demo and architecture](docs/demo.md) · [Bilingual project summary](docs/portfolio.md) · [Evaluation records](release_metrics.json)

## Product tour

![Quarterly review of synthetic company A001 with a pending approval](docs/liquidity.png)

| [Bankruptcy scoring](docs/scoring.png) | [Model performance](docs/dashboard.png) | [Filing lookup](docs/filings.png) |
| --- | --- | --- |
| ![SHAP contributions](docs/scoring.png) | ![Review budget and recall](docs/dashboard.png) | ![Microsoft FY2025 statement sources](docs/filings.png) |

## PDF and HTML reconciliation

Open Annual report and enter `2025 total revenue and net income`. The HTML link opens the original statement. The PDF link points to the corresponding page in the [archived Microsoft FY2025 annual report](https://www.annualreports.com/HostedData/AnnualReports/PDF/NASDAQ_MSFT_2025.pdf). Some PDF viewers ignore page anchors, so the page number also appears in the button.

Run `python pdf_audit.py` with the web dependencies to fetch the PDF into data/, verify its SHA-256 and rebuild [the evidence snapshot](pdf_evidence.json). The parser checks titles, units, year order, column counts and accounting negatives on pages 40, 42 and 43. All 39 selected amounts across 15 line items matched the HTML index. A failed rebuild leaves the previous snapshot intact. The UI compares queried amounts against that snapshot without downloading documents at request time.

This checks consistency across two representations of one filing. It does not measure extraction accuracy across issuers. The parser targets this specific text PDF and does not handle scans.

## MAS credit risk search

Open **MAS credit risk** and try `4.5.1`, `行业集中度` or `Who approves the stress testing policy?`. The [search screen](docs/policy.png) and POST /policy use 12 manually paraphrased notes from [MAS Guidelines on Risk Management Practices — Credit Risk](https://www.mas.gov.sg/-/media/mas/regulations-and-financial-stability/regulatory-and-supervisory-framework/risk-management/credit-risk.pdf). Verify the clause and edition in the PDF. The source site may return a maintenance page. Notes are offline research aids, never applied to scoring or approval. They do not cover the full document or establish current compliance.

BM25 runs without downloads. After neural setup, compare the same query with MiniLM, reciprocal rank fusion and cross-encoder reranking of the top ten. Try *How should a lender size provisions against pledged property?* BM25 finds no matching terms. The policy index allows semantic retrieval without lexical overlap when maximum cosine similarity reaches 0.30. This development threshold was selected after inspecting the examples and six negative probes. It cannot guarantee relevance. Chinese input uses a limited glossary.

| Strategy | Hit@1 | Hit@3 | MRR@3 |
|---|---:|---:|---:|
| BM25 | 18/24 | 18/24 | 0.7500 |
| MiniLM | 20/24 | 21/24 | 0.8542 |
| Hybrid | 20/24 | 21/24 | 0.8542 |
| Hybrid + cross-encoder | 22/24 | 22/24 | 0.9167 |

Run `python eval_policy.py` after neural setup. [Per-query results](policy_metrics.json) include misses. Two hand-written prompts target each clause, including paraphrases added after the first 12 direct queries saturated all methods. Each has one reference clause. These are development retrieval metrics, with no held-out estimate or generated-answer evaluation.

## Held-out queries and failure analysis

[Freeze commit](https://github.com/carus7749/FinRisk-Agent/commit/5f98135) · [Prompts](holdout.json) · [Results](release_metrics.json)

The same 12 notes were searched with 24 new English and Chinese questions plus eight unsupported probes. The prompts were written with knowledge of the corpus and committed before running the benchmark. This tests new phrasing on known clauses. Each positive has one reference clause. No retrieval parameters changed after the freeze.

| Pipeline | Hit@1 | Hit@3 | MRR@3 | Empty on unsupported |
|---|---:|---:|---:|---:|
| BM25 | 13/24 | 16/24 | 0.5903 | 5/8 |
| MiniLM | 17/24 | 23/24 | 0.8194 | 3/8 |
| Hybrid | 16/24 | 22/24 | 0.7639 | 3/8 |
| Hybrid + cross-encoder | 20/24 | 22/24 | 0.8681 | 3/8 |

Reranking improved first position over hybrid alone by four hits. Dense search found one more reference in the top three. Five unsupported probes still returned candidates with reranking. An empty result measures retrieval abstention only.

### Citation stress test

Across four synthetic financial claims, the original quote, source and number checks blocked 12 of 24 unsupported variants. Adding bilingual direction, scale and metric checks blocked 24 of 24 while retaining four supported controls. These were targeted regression cases used during development. No live generator or judge was used. The checks cannot establish semantic faithfulness. See [limitations and reproduction](docs/demo.md#reproduce-the-experiments).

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
- **Retrieval:** see retrieval_metrics.json for per-question ranks and timings. BM25, 64-dimensional SVD baseline, 384-dimensional MiniLM, reciprocal rank fusion and a cross-encoder reranking ten candidates were evaluated on 354 chunks. BM25 tied the baseline for top-1 hits and was faster. Chinese queries use a small terminology dictionary. Keyword checks cover selected units and directions. They cannot verify meaning. Online filing generation has only been tested with mocked responses.

## Entry points and limitations

- web.py and index.html serve the UI. portfolio.py owns the LangGraph review flow. CLI examples: python portfolio.py or python portfolio.py --sample 1 after training.
- Pending reviews use in-memory checkpoints with one server worker. Up to 32 drafts are retained for up to 30 minutes of eligibility. The demo has no user authentication or durable audit log. Do not expose it to the public internet or use it for lending decisions.
- check_*.py and diagnose.py are development probes outside the review workflow. The optional legacy check_interactions.py probe additionally needs google-genai.
- Generated models, original documents, credentials and local reports are excluded from version control.

## Data and model credits

- [Taiwanese Bankruptcy Prediction](https://archive.ics.uci.edu/dataset/572/taiwanese+bankruptcy+prediction), UCI Machine Learning Repository, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Historical Taiwan Economic Journal observations, 1999–2009. Derived fold statistics and aggregate distributions are included here.
- [Microsoft Annual Report 2025](https://www.microsoft.com/investor/reports/ar25/index.html). Selected line item values in USD millions are stored in msft_facts.json. Original narrative is fetched locally.
- Quantized ONNX models from [Xenova/all-MiniLM-L6-v2](https://huggingface.co/Xenova/all-MiniLM-L6-v2) and [Xenova/ms-marco-MiniLM-L-6-v2](https://huggingface.co/Xenova/ms-marco-MiniLM-L-6-v2). Weights are downloaded separately.
