# Security Model — AEGIS Nexus

AEGIS Nexus is treated as financial infrastructure. Security is a first-class
requirement, not a later hardening pass. This document states the threat model
and the controls; mechanisms are implemented progressively and their status is
tracked in [../LIMITATIONS.md](../LIMITATIONS.md).

## Assets to protect

- Payment event data (even pseudonymized) and its tenant boundaries.
- Audit records and policy decisions (integrity).
- Secrets: DB credentials, service tokens, JWT signing keys, Razorpay keys.
- The execution path — the ability to cause any action in the world.
- Model artifacts and the investigation/decision outputs.

## Threat model (STRIDE-oriented)

- **Spoofing:** forged webhooks, impersonated services/operators.
  → signed webhooks (HMAC, raw body, timestamp freshness, constant-time compare),
  JWT auth for operators, `X-Service-Token` for internal calls.
- **Tampering:** altered events or audit trail.
  → idempotent append-only intake; audit log write-only from the policy path.
- **Repudiation:** "the system did X, nobody approved it."
  → every action carries an auditable decision record incl. approver.
- **Information disclosure:** cross-tenant leakage, secrets in logs/prompts.
  → tenant isolation (see TENANT_ISOLATION.md); secrets only from env; log/prompt
    redaction; no secrets in frontend or source control.
- **Denial of service:** flash-sale-style spikes, abusive clients.
  → rate limiting, backpressure, bounded concurrency at the gateway.
- **Elevation of privilege:** AI or a tenant acquiring execution rights.
  → AI output is never authorization; policy engine is the only execution path.

## Controls

- **AuthN:** JWT (operators), service token (internal), signed webhooks (intake).
- **AuthZ:** role-based access control; tenant-scoped queries enforced server-side.
- **Secrets:** read from environment/secret store only; never committed; `.env`
  gitignored; `.env.example` holds placeholders. Razorpay keys test-mode only.
- **Transport/at rest:** TLS in transit; encryption at rest where the datastore
  supports it. Stated honestly — not claimed where not configured.
- **Validation:** typed schemas + input validation at every boundary.
- **Idempotency & replay protection:** stable event ids; dedup; nonce/timestamp
  windows on webhooks.
- **Audit:** append-only audit of policy decisions and executed actions.
- **Data retention:** configurable retention; minimization by default.

## Execution safety (the critical control)

A model-generated recommendation is **not** authorization. The policy engine
enforces, for every proposed action: permitted action types; retry limits;
duplicate prevention; customer consent; merchant authorization; transaction
eligibility; risk thresholds; human-approval requirements; and full
auditability. Sensitive real payment actions require explicit human approval.
The initial system recommends and uses **simulated** execution only.

## Status

M0 defines this model. Enforcement mechanisms are implemented from M1 (tenant
boundaries, idempotency, service auth) onward and from M5 (policy-bounded
execution). Nothing above is claimed as live until it is listed implemented in
LIMITATIONS.md.
