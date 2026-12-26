# FinRisk Agent · 项目素材 / Portfolio bullets

按岗位选两条。GitHub https://github.com/carus7749/FinRisk-Agent

## AI Agent / Applied AI

- 基于 LangGraph、FastAPI 和 SQLite 搭建金融分析智能体，接入工具路由、参数校验及人工审批。在 100 道实测请求中，首轮路由与参数联合命中 92 道，计入 4 次 HTTP 失败。
- 对 12 条 MAS 信用风险指引摘要开展四种检索策略对比。在预先固定的 24 道新题上，混合检索结合交叉编码器重排序将 Hit@1 从 BM25 的 54.2% 提升至 83.3%。

- Built a LangGraph and FastAPI financial review assistant with validated tool calls and human approval. Matched routing and arguments on 92 of 100 first attempts, counting four HTTP failures as misses.
- Benchmarked four retrieval pipelines over 12 MAS credit risk summaries. Hybrid retrieval with cross-encoder reranking reached 83.3% Hit@1 versus 54.2% for BM25 on 24 held-out queries.

## ML / Risk

- 使用 LightGBM 和五折分层交叉验证对 6,819 条企业样本进行风险排序，平均 ROC-AUC 为 0.9378。按折选取评分最高的约 10% 样本，覆盖 220 个破产样本中的 171 个，并通过 TreeSHAP 展示个体特征贡献。
- Ranked 6,819 historical company observations using LightGBM and explained individual scores with TreeSHAP. Achieved mean five-fold ROC-AUC of 0.9378 and captured 171 of 220 bankruptcy cases in a 685-row review queue.

## Data engineering

- 对微软 FY2025 三张财务报表进行 PDF 与 HTML 交叉核验，匹配 15 个科目的 39 个金额，提供原始页码追溯。
- Reconciled 39 amounts across 15 line items in three Microsoft FY2025 statements, linking HTML results to PDF source pages.

口径提醒：新题沿用相同语料，另有 8 道范围外问题，其中重排序仅对 3 道返回空结果。合成回答检查不能当作线上模型忠实度。风险评分未校准，历史回测不能推算实际收益。
