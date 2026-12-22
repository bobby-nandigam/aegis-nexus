# Ablation Study — AEGIS Nexus

The AI-removal protocol (EXPERIMENTAL_METHODOLOGY.md): for each core AI engine, run the full system vs the system with exactly that component removed, on identical data and seeds. A core AI component must cause a meaningful, measured capability loss when removed. If a rule-based variant matches it, that is a finding to investigate — not to hide.

_Last generated: 2026-12-22. This file is started at M2 and grows as later engines (M3–M6) add ablations #2–#6._

## Ablation #1 — remove the learned event representation

**Removed component:** the learned encoder (masked / contrastive).
 **Ablated system:** falls back to exactly the hand-crafted feature baseline (enforced in code by `tests/test_ablation_contract.py`).

Capability delta = learned metric − baseline metric, per seed, reported as mean ± 95% CI. A positive, CI-excludes-zero delta is evidence the learned representation adds measured capability.

### Held-out incident families (primary)

| Learned system vs baseline | ARI | NMI | Purity | P@k (macro) | P@k (incident) |
|---|---|---|---|---|---|
| Masked-event − Baseline | -0.220 [-0.378, -0.062] | -0.249 [-0.437, -0.061] | -0.093 [-0.176, -0.010] | -0.340 [-0.435, -0.244] | -0.437 [-0.546, -0.327] |
| Contrastive − Baseline | -0.216 [-0.389, -0.043] | -0.246 [-0.443, -0.050] | -0.093 [-0.176, -0.010] | -0.304 [-0.366, -0.242] | -0.391 [-0.481, -0.301] |

**Finding:** no learned system shows a CI-positive gain over the baseline on this configuration — reported as-is (insufficient evidence that the learned representation adds capability at this scale).

### Temporal holdout (secondary)

| Learned system vs baseline | ARI | NMI | Purity | P@k (macro) | P@k (incident) |
|---|---|---|---|---|---|
| Masked-event − Baseline | -0.042 [-0.068, -0.016] | -0.142 [-0.184, -0.100] | -0.049 [-0.061, -0.036] | -0.247 [-0.316, -0.178] | -0.282 [-0.362, -0.202] |
| Contrastive − Baseline | -0.041 [-0.072, -0.009] | -0.142 [-0.185, -0.099] | -0.049 [-0.061, -0.036] | -0.236 [-0.289, -0.184] | -0.274 [-0.337, -0.210] |

**Finding:** no learned system shows a CI-positive gain over the baseline on this configuration — reported as-is (insufficient evidence that the learned representation adds capability at this scale).

## Interpretation

Read the deltas, not a narrative: where a CI for a learned system excludes zero and is positive, the learned representation is contributing measured capability on that metric; where it straddles zero or is negative, the honest conclusion is that on this data, at this scale, the hand-crafted baseline is competitive and the learned component is not yet justified. Both outcomes are legitimate M2 findings and drive whether Engine 1 is redesigned before M3.
