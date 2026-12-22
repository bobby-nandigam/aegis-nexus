# AEGIS Nexus — Payment Simulator

A seeded, deterministic synthetic payment network. **Standard-library Python
only** (no pip install). Emits raw payment events (the ingest wire format) and
writes hidden incident ground-truth labels to a *separate* file — labels never
appear in the event stream, so no inference path can cheat.

## Run

```bash
cd services/simulation-engine

# Write 100k events + labels to disk (shared-dependency incident):
python3 -m aegis_sim.cli --events 100000 --mode known \
    --scenario shared_dependency_failure \
    --out ../../data/events.ndjson --labels ../../data/labels.json

# Or stream straight into the ingest API in batches:
python3 -m aegis_sim.cli --events 100000 \
    --ingest-url http://localhost:8080 --service-token "$SERVICE_TOKEN"
```

Key flags: `--seed` (reproducibility), `--merchants`, `--tenants`, `--events`
(scales to 1M), `--duration-hours`, `--mode`
(`normal|known|unknown|multiple|delayed|adversarial`), `--scenario`.

## Guarantees

- **Deterministic:** same seed + config ⇒ byte-identical events.
- **Privacy-safe:** only infrastructure-behavioural fields; exact amount is in
  `amount_minor` (bucketed on ingest); no credentials or PII.
- **No label leakage:** incident identity/cause live only in `--labels`.
- **Realistic faults:** missing webhooks, duplicate webhooks (shared id → tests
  idempotency), latency spikes, cross-merchant shared-dependency failures, and
  an adversarial "looks-correlated-but-isn't" scenario.

## Tests

```bash
cd services/simulation-engine
python3 -m unittest discover -s tests -v
```

Covers determinism, no-label-leakage, wire-shape, volume, shared-vs-unrelated
labelling, and multi-tenant partitioning.
