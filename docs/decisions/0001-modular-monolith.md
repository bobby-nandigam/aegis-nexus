# ADR 0001 — Modular monolith over microservices (initially)

- **Status:** accepted (M0)
- **Date:** 2026-12-22

## Context

The product spans ingestion, normalization, privacy, several AI engines, a
policy engine, an API gateway and a frontend. A full microservice deployment up
front would mean many repos/processes, network boundaries, and operational
overhead before any capability is proven — on a 16 GB local target.

## Decision

Build a **modular monolith**: two processes (Go core, Python intelligence), with
each logical context owning its own tables and exposed only through a narrow,
typed interface. Context boundaries are enforced in code (no cross-context table
access); the process boundary is operational convenience.

## Why necessary

It lets us ship vertical slices fast and keep the system runnable while
preserving the *seams* needed to split any context into its own service later.

## Alternatives considered

- **Full microservices now:** real isolation, but heavy ops cost and slower
  iteration; premature given nothing is proven. Rejected for now.
- **Single undifferentiated app:** fastest to write, but no seams — expensive to
  pull apart later, and tempts cross-context coupling. Rejected.

## Trade-offs

Gain: speed, simplicity, low local footprint, future splittability. Cost:
discipline required to keep boundaries honest; a shared process can mask coupling
if we are careless (mitigated by enforced interfaces and tests).

## How tested

Boundary tests assert no context reads another's tables; the Go/Python split is
a hard process boundary exercised by integration tests from M1.

## If it fails

If a context needs independent scaling or isolation (e.g. the AI service under
load), it is extracted to its own service — the typed interface already exists,
so extraction is mechanical. The trigger and outcome get a follow-up ADR.
