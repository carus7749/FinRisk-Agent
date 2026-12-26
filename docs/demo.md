# Three-minute interview demo

Run the [local setup](../README.md#local-setup) and open /en. No paid service is required. If weights are unavailable, use the saved evaluation for the final comparison.

1. **0:00–0:45 · Case review.** Select A001, 2026Q2. The current ratio fell from 1.20 to 0.80. Reject the draft to demonstrate that export is withheld. Re-run and approve to show the reviewed text. The 1.00 cutoff is a demo rule.
2. **0:45–1:25 · Review capacity.** On Model performance, change the queue from 10% to 20%. Historical positives captured rise from 171 to 195 out of 220. Ask what the extra reviews cost. These are out-of-fold rankings on separate anonymized data.
3. **1:25–2:00 · Trace a number.** In Annual report, query `2025 Additions to property and equipment`. Check the negative sign against page 43. Values are in USD millions. The two formats describe the same filing.
4. **2:00–3:00 · Retrieval trade-off.** In MAS credit risk, search `How should a lender size provisions against pledged property?` with BM25, then Hybrid + Cross-Encoder after neural setup. This is a development example. Show [new-query results](../release_metrics.json) and explain why returning a plausible clause on an unsupported question is risky. Relevance still requires review.

## System boundaries

```mermaid
flowchart TD
    UI[Bilingual UI] --> API[FastAPI]
    API --> G[LangGraph review]
    API --> F[Microsoft statements]
    API --> R[Evidence search]
    G --> H[Human decision]
    H -->|Approved| E[Export]
    F --> P[HTML and PDF reconciliation]
    R --> M[MAS clause candidates]
    R --> A[Annual report passages]
    A --> L[Optional Groq draft]
    L --> V[Citation and claim checks]
    V -->|Fail| S[Show passages only]
    V -->|Pass| T[Show cited draft]
```

## Reproduce the experiments

After neural setup, run `python release_eval.py > reports-local.json` and compare with the checked-in JSON. The benchmark runs locally. The original citation check is replayed with only the added tag checks disabled. Each synthetic candidate contains one claim. The test sender substitutes a fixed response for Groq, so model behavior and real-world hallucination rates remain unmeasured.

For a failure example, a quote with two dates and amounts can pass all tag checks even when the amounts are assigned to the wrong dates. Negation, currency conversions and uncommon synonyms also need review. A separate live study would require collecting model responses, splitting claims and independently labeling evidence support.
