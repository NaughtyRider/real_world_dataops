# ADR-0013: Retrieval augmentation deferred, with hybrid search and reranking

- Status: Accepted as deferred work, 2026-11-29
- Context: the 2026-11-29 request to add reranking and hybrid search to RAG

## Decision

Retrieval isn't part of the 28-hour R1:
- It isn't on the must-deliver list.
- R1 has no spare time.
- ADR-0001 rule 3 forbids feature expansion during implementation.
- R1's playbook already fixes which evidence and runbook apply to a schema-drift incident.

The optional runbook experiment from plan v2 §8 moves here.

### Design

When retrieval is built, after Day 14:
- **Corpus:** runbooks, data contracts, metric definitions and incident history. Each is chunked by section, and every chunk carries its tenant and document version.
- **Lexical retrieval:** Postgres full-text search (`websearch_to_tsquery`, `ts_rank_cd`).
- **Dense retrieval:** pgvector with an HNSW index. Embeddings come from a local CPU model, or from Gemini embeddings on synthetic text only.
- **Hybrid fusion:** reciprocal rank fusion (k = 60) over the top 50 of each list.
- **Reranking:** a cross-encoder on CPU scores the fused top 20 and keeps 5.
- **Permission-aware:** the tenant filter applies inside both queries, before ranking, never after.
- **Untrusted input:** retrieved text is delimited like any source content. It can inform recommendations, but it can never confirm a claim; only evidence can (ADR-0006).

### Adoption gate

Each stage is kept only if it measurably improves held-out results over the stage before it. The ablation order:
1. Static mapping from incident type to runbook (the baseline).
2. Lexical only.
3. Dense only.
4. Hybrid.
5. Hybrid plus rerank.

Metrics:
- Retrieval: recall@5, MRR@10 and nDCG@10 on labelled queries.
- End to end: root-cause accuracy and false confirmations on the held-out investigation set, compared pairwise with an exact McNemar test.

Expected outcome, stated in advance: with about 30 runbooks, lexical search will probably saturate, and dense retrieval and reranking won't show a gain. A meaningful test needs a larger corpus with near-duplicate distractors, a few hundred chunks.

### Costs when built

- The `pgvector` extension, which the official Postgres image doesn't include.
- An embedding model.
- A reranker, which needs a CPU inference runtime of several hundred MB and adds latency to every query. That latency should be measured on this laptop.

## Changing the schedule

Bringing retrieval inside the 14 days needs a superseding ADR that names what gets cut. Nothing on ADR-0001's never-cut list qualifies.
