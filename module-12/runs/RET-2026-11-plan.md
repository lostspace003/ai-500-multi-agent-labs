# RET-2026-11 · retire claims-summarizer

1. announce: Deprecation now, Sunset 2026-12-31 to nordwest-broker-agent, monthly-report-job
2. edge: 410 Gone for unpinned callers; pinned callers served with a warning until 2026-12-31
3. archive: traces container traces-summarizer, prompts and evals to cold storage (10 years)
4. dependencies: remove from nordwest-broker-agent, monthly-report-job; drop its edge to claims-tools in the Module 9 graph
5. identity: disable id-claims-summarizer, then delete after 30 days
6. compute: delete container app claims-summarizer and deployment gpt-4o-summarizer
7. operations: delete alerts claims-summarizer-p95, claims-summarizer-errors; retire runbook RB-021 summarizer timeouts
