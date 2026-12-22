# Tenant Isolation & Privacy — AEGIS Nexus

Cross-merchant intelligence is the product's differentiator, and it is also its
sharpest privacy risk. The rule is absolute: **no merchant/tenant ever accesses
another tenant's raw transaction data.** Network-level intelligence is derived
only from aggregated, pseudonymous, minimized signals.

## Principles

1. **Isolation by default.** Every query is tenant-scoped server-side. There is
   no code path that returns another tenant's raw events to a caller.
2. **Data minimization.** Only infrastructure-behavioural fields are retained for
   modelling (see EVENT_SCHEMA.md). PII and credentials are never stored.
3. **Pseudonymous identifiers.** Merchant/issuer/processor/customer ids are
   opaque and salted per tenant; they are not business identities.
4. **Aggregated network signals.** Cross-merchant discovery consumes aggregates
   and embeddings, not raw per-tenant rows. Shared findings expose *that* a
   pattern spans tenants and the supporting evidence class — never another
   tenant's raw data.
5. **Explicit sharing boundaries.** What may cross the tenant boundary is an
   allow-list of aggregate signal types, documented and enforced, not incidental.
6. **Access control + audit.** RBAC on every read; audited access to
   cross-tenant aggregates.

## Merchant-facing portal

The Merchant Reliability Portal shows a tenant **only** what it is authorized to
see: its own reliability, and network-level signals in aggregated,
non-attributable form. It never reveals another merchant's identity, volume, or
raw behaviour.

## Privacy-preserving learning

Federated learning and differential privacy are candidate techniques for
training on cross-tenant data without centralizing raw rows. They will be
implemented **only if** the engineering justifies them, and **claimed only if
actually implemented** — with parameters (e.g. DP epsilon) stated. Until then,
cross-merchant learning operates on centrally-held *aggregates* of pseudonymized
signals, and that is what the docs say.

## Testing

Tenant-isolation tests are part of the suite from M1: attempts to read across
tenants must fail; aggregate outputs must be non-attributable; audit entries must
exist for cross-tenant aggregate access. Status tracked in LIMITATIONS.md.
