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
| Masked-event (hidden) − Baseline | -0.218 [-0.371, -0.065] | -0.248 [-0.435, -0.061] | -0.093 [-0.176, -0.010] | -0.334 [-0.434, -0.233] | -0.431 [-0.567, -0.295] |
| Contrastive (hidden) − Baseline | -0.225 [-0.379, -0.072] | -0.245 [-0.442, -0.048] | -0.093 [-0.176, -0.010] | -0.332 [-0.403, -0.261] | -0.425 [-0.538, -0.313] |
| Masked-surprise (recon-error) − Baseline | -0.206 [-0.318, -0.094] | -0.178 [-0.308, -0.049] | -0.093 [-0.176, -0.010] | -0.056 [-0.077, -0.035] | -0.070 [-0.078, -0.061] |
| Masked-combined (hidden⊕surprise) − Baseline | -0.217 [-0.384, -0.049] | -0.247 [-0.441, -0.052] | -0.093 [-0.176, -0.010] | -0.208 [-0.233, -0.183] | -0.276 [-0.301, -0.251] |

**Finding:** no learned system shows a CI-positive gain over the baseline on this configuration — reported as-is. Closest learned readout on incident P@k: **Masked-surprise (recon-error)**, Δ=-0.070 vs baseline.

### Temporal holdout (secondary)

| Learned system vs baseline | ARI | NMI | Purity | P@k (macro) | P@k (incident) |
|---|---|---|---|---|---|
| Masked-event (hidden) − Baseline | -0.045 [-0.070, -0.019] | -0.143 [-0.181, -0.105] | -0.049 [-0.061, -0.036] | -0.246 [-0.314, -0.177] | -0.283 [-0.359, -0.206] |
| Contrastive (hidden) − Baseline | -0.045 [-0.075, -0.016] | -0.141 [-0.180, -0.102] | -0.049 [-0.061, -0.036] | -0.239 [-0.306, -0.171] | -0.272 [-0.351, -0.192] |
| Masked-surprise (recon-error) − Baseline | -0.033 [-0.059, -0.007] | -0.099 [-0.133, -0.065] | -0.049 [-0.061, -0.036] | -0.086 [-0.118, -0.055] | -0.097 [-0.135, -0.058] |
| Masked-combined (hidden⊕surprise) − Baseline | -0.041 [-0.070, -0.011] | -0.141 [-0.185, -0.096] | -0.049 [-0.061, -0.036] | -0.184 [-0.224, -0.144] | -0.213 [-0.256, -0.169] |

**Finding:** no learned system shows a CI-positive gain over the baseline on this configuration — reported as-is. Closest learned readout on incident P@k: **Masked-surprise (recon-error)**, Δ=-0.097 vs baseline.

## Interpretation

Read the deltas, not a narrative: where a CI for a learned system excludes zero and is positive, the learned representation is contributing measured capability on that metric; where it straddles zero or is negative, the honest conclusion is that on this data, at this scale, the hand-crafted baseline is competitive and the learned component is not yet justified. Both outcomes are legitimate M2 findings and drive whether Engine 1 is redesigned before M3.
