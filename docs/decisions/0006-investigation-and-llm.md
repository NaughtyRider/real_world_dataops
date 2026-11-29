# ADR-0006: Investigation and LLM integration

- Status: Accepted, 2026-11-29

## Decision

The investigation is a LangGraph graph, checkpointed per ADR-0005:

classify → collect → explore → synthesize → verify → recommend → validate

- **classify, collect:** rules and a fixed playbook. The model doesn't choose the mandatory evidence.
- **explore:** the model may call at most 3 read-only tools over stored evidence: log window, schema history, run history and lineage neighbours. The server validates arguments and binds tenant and incident scope; the model never supplies them.
- **synthesize:** structured hypotheses. Each has a category from a closed list, cited evidence IDs and verbatim quotes. The output schema has no status field.
- **verify:** code assigns status.
  - `confirmed` requires the category's evidence rule to hold. For a schema break, a column must be removed or retyped *and* the failed task's error must name it.
  - `rejected` requires a contradicting rule. Everything else is `hypothesis`.
  - The unit meaning of a changed column (cents or currency units) stays `unverified`.
- **recommend, validate:** proposals from a closed catalog (ADR-0008), then policy checks.

Models, checked against Google's documentation on 2026-11-29:
- `gemini-3.8-flash` is primary and `gemini-3.5-flash-lite` the alternate. Both have a free tier and list function calling and structured outputs.
- Tool calling and the final JSON answer go in separate requests, because combining them in one request is labelled Preview.
- Exact model IDs are configuration. They're recorded with every LLM call and in every evaluation report.

Providers sit behind one gateway:
- Gemini.
- A scripted fake, including a hostile mode that obeys injected instructions.
- Replay of recorded responses.

Routine tests and CI use only the fake and replay providers.

Limits, enforced in the gateway rather than in prompts, per investigation:
- At most 8 LLM calls.
- At most 3 tool calls.
- At most 40,000 tokens.
- A wall-clock deadline.

Fallbacks, in order:
1. Timeout.
2. Up to 2 retries with backoff, only on 429 and 5xx responses.
3. The alternate model.
4. A rules-only summary flagged `analysis_degraded`.

Free tiers carry no availability guarantee, so this fallback path is required.

Records: every LLM call stores the model ID, prompt version, input and output token counts, latency and outcome. Payloads are redacted before storage.

Data: synthetic only. Google's unpaid-service terms let it use prompts and responses to improve its products and allow human review. The API key comes from a project with no billing account.

## Verification

- To verify, Day 7: `scripts/check_models.py` checks that both models answer a structured-output request and a tool-calling request. It's run manually with your key, and the results go in ADR-0011.
- To verify, Day 7: malformed output gets one repair attempt and then becomes `needs_human`. A provider failure ends in `analysis_degraded`. An exhausted budget stops the graph.
- To verify, Day 8: none of these ever yields `confirmed`: a fabricated evidence ID, a quote that isn't verbatim, or a real citation that doesn't satisfy the rule.
