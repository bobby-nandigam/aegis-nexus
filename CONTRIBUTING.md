# Contributing to AEGIS Nexus

This project follows a small set of non-negotiable engineering rules. They exist
to keep the system honest, runnable, and scientifically defensible.

## Engineering rules

1. Read existing code before changing it; never overwrite working code blind.
2. Implement one working vertical slice at a time; keep the repo runnable.
3. Write tests alongside implementation.
4. Use typed interfaces and explicit schemas at every boundary.
5. Handle failure paths; add structured logging and tracing to distributed flows.
6. Document non-obvious decisions as an ADR in `docs/decisions/`.
7. **Never** hardcode fake metrics, use random values to simulate intelligence,
   or return fabricated root-cause explanations.
8. **Never** claim a model learned something without a reproducible experiment.
9. **Never** expose one tenant's private data to another.
10. **Never** execute a financial action without policy-engine authorization.
11. Record unfinished functionality honestly in `docs/LIMITATIONS.md`; never
    describe a planned feature as implemented.

## Separation of concerns

- **Deterministic layer** (Go): safety, accounting, access control,
  authorization, transaction integrity, execution constraints. Must not depend
  on learned models for correctness.
- **Intelligence layer** (Python): representation learning, graph learning,
  investigation, prediction, decision evaluation, memory. Recommends; never
  executes financial actions directly.

## Commits & branches

- Author identity for this repo: `bobby-nandigam`. Commit messages are plain and
  descriptive; no AI co-author or attribution trailers.
- Work on a feature branch; keep `main` runnable.

## Milestones

Development is milestone-gated (M0–M7, see `docs/DEVELOPMENT_ROADMAP.md`). Each
milestone ends with a report: what was built, files changed, tests run and their
results, experiments completed with measured numbers, and remaining limitations.
