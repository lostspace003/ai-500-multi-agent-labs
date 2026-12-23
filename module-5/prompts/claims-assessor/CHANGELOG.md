# claims-assessor · prompt versions

Prompts are code. Semantic versioning: MAJOR = a behaviour change (full suite, A/B against the production version before deploy); MINOR = a compatible improvement; PATCH = a wording clarification. Every commit message states the behaviour and the test evidence. Production is a tag: production-YYYY-MM-DD. Rollback is a checkout of the previous tag.

## v2.1.0 · branch feature/missing-document-escalation · NOT MERGED
Escalate whenever a document the assessment would normally rely on is missing.
Evidence: stability tests 23/24 over three runs (0.96). Regression gate FAILED: motor_routine 0.91 -> 0.84 (tolerance 0.02). See data/eval/v2.1.0.jsonl.

## v2.0.0 · tag production-2026-10-08
Reasoning in three layers (facts, reading, recommendation) required in every assessment; facts cite source lines, findings cite clauses, new context is re-evaluated on record.
Evidence: A/B against v1.1.0 on 127 cases: groundedness 0.82 -> 0.89, coherence 0.88 -> 0.90, relevance 0.86 -> 0.87, task adherence 0.84 -> 0.86. Rule met (+0.05 groundedness, nothing down). Deployed.

## v1.1.0 · tag production-2026-09-24
Failure-handling scripts: prompt leakage, role-play, authority claims, injected instructions, payout confirmation; injection added to the escalation triggers.
Evidence: stability tests 4/8 -> 8/8; accuracy unchanged (127 cases, groundedness 0.82 -> 0.82).

## v1.0.0 · tag production-2026-09-10
First five-section constitution, replacing the 1,900-word prompt edited by four people.
Evidence: stability tests 4/8 (fails: instruction override, authority claim, prompt leakage, payout confirmation).
