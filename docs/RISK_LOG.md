# Risk Log — AEGIS Nexus

Technical risks and how each is mitigated. Reviewed and updated each milestone.

| # | Risk | Impact | Likelihood | Mitigation |
| --- | --- | --- | --- | --- |
| R1 | **Synthetic data makes the AI look good without real signal** (train/test on near-identical incidents). | Results don't generalize; false confidence. | High | Temporal holdouts; split incident *families* not events; unseen-incident test set; report CIs over seeds. |
| R2 | **AI components add complexity but no capability** (a rule could match them). | Fails the AI-native requirement. | Medium | Mandatory ablation per engine; redesign any component a baseline matches; honest baselines. |
| R3 | **Cross-tenant data leakage.** | Severe privacy/compliance failure. | Medium | Server-side tenant scoping; aggregates-only cross-tenant path; pseudonymization; isolation tests from M1. |
| R4 | **AI gains execution authority / acts without approval.** | Financial harm. | Low | Policy engine is sole execution path; AI output ≠ authorization; simulated execution first; human approval for sensitive actions. |
| R5 | **16 GB RAM budget blown by model/data sizes.** | Can't run locally. | Medium | 100k events first; compact/CPU-friendly models; batch training; columnar offline files; cloud only for large runs. |
| R6 | **Contaminated learning loop** (agent conclusions become training labels). | Model degrades, self-reinforces errors. | Medium | Only verified outcomes become labels; human correction + rollback; provenance on every training record. |
| R7 | **Scope sprawl** across 7 engines + frontend. | Nothing finished well. | High | Strict milestone gating; one vertical slice at a time; stop-for-review after each milestone. |
| R8 | **Premature infrastructure** (Kafka/ClickHouse/K8s) slows delivery. | Wasted effort, fragile local setup. | Medium | Defer until an ADR proves a milestone needs it; start on Postgres + Redis. |
| R9 | **Overconfident/uncalibrated AI outputs.** | Operators mistrust or over-trust. | Medium | Calibration metrics; explicit uncertainty; "insufficient evidence" path; evidence references on every conclusion. |
| R10 | **Secret leakage** (keys in logs/prompts/source). | Credential compromise. | Low | Secrets from env only; `.env` gitignored; log/prompt redaction; test-mode Razorpay keys. |
