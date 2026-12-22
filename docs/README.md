# AEGIS Nexus — Documentation Index

Each document is marked with its status. "Pending (Mx)" means it is intentionally
not written yet because it documents results or interfaces that do not exist
until milestone *x*. We do not pre-write documents that would have to fabricate
results. See [LIMITATIONS.md](LIMITATIONS.md) for the authoritative status.

## Written in M0 (foundations)

| Document | Purpose |
| --- | --- |
| [product/PRODUCT_SPEC.md](product/PRODUCT_SPEC.md) | Product identity, personas, scope, definition of done. |
| [architecture/SYSTEM_ARCHITECTURE.md](architecture/SYSTEM_ARCHITECTURE.md) | Services, boundaries, data stores, dataflow. |
| [architecture/EVENT_SCHEMA.md](architecture/EVENT_SCHEMA.md) | Canonical payment event model and feature policy. |
| [research/AI_RESEARCH.md](research/AI_RESEARCH.md) | Research questions, candidate approaches, ablation design. |
| [security/SECURITY_MODEL.md](security/SECURITY_MODEL.md) | Threat model, authn/z, secrets, audit, execution safety. |
| [security/TENANT_ISOLATION.md](security/TENANT_ISOLATION.md) | Tenant boundaries, data minimization, privacy design. |
| [experiments/EXPERIMENTAL_METHODOLOGY.md](experiments/EXPERIMENTAL_METHODOLOGY.md) | How every claim is measured; ablation protocol. |
| [DEVELOPMENT_ROADMAP.md](DEVELOPMENT_ROADMAP.md) | Milestones M0–M7 and deliverables. |
| [RISK_LOG.md](RISK_LOG.md) | Technical risks and mitigations. |
| [LIMITATIONS.md](LIMITATIONS.md) | Honest implemented-vs-pending ledger. |
| [decisions/0001-modular-monolith.md](decisions/0001-modular-monolith.md) | ADR: modular monolith over microservices. |
| [decisions/0002-technology-stack.md](decisions/0002-technology-stack.md) | ADR: initial stack and deferred infrastructure. |

## Written in M1 (event infrastructure + simulator)

| Document | Purpose |
| --- | --- |
| [DATASET_SPECIFICATION.md](DATASET_SPECIFICATION.md) | The seeded simulator, event format, scenarios, and measured reference run. |
| [API_SPECIFICATION.md](API_SPECIFICATION.md) | Ingest + tenant-scoped read endpoints and the replay CLI. |

## Pending (written when the work exists)

| Document | Written in |
| --- | --- |
| MODEL_EVALUATION.md | M2 (after first trained model) |
| ABLATION_STUDY.md | M2 onward (grows per engine) |
| BENCHMARK_RESULTS.md | M7 (after the benchmark suite runs) |
| DEPLOYMENT.md | M7 (after a deployable build exists) |

Architecture and sequence diagrams are added under `architecture/` as the
corresponding slices are built, not before.
