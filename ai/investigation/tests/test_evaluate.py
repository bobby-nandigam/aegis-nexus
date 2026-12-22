from aegis_investigate.evaluate import aggregate, evaluate_system
from aegis_investigate.reasoner import InvestigationReport
from aegis_investigate.evidence import EvidenceItem

_EV = [EvidenceItem("breadth", 0.3, "x")]


def _rep(h, conf, abstained=False):
    return InvestigationReport(hypothesis=h, confidence=conf, cited_evidence=_EV, abstained=abstained)


def test_evaluate_counts_accuracy_false_conclusion_and_abstention():
    preds = [
        (_rep("systemic_latency", 0.8), "systemic_latency", "systemic"),   # correct
        (_rep("insufficient_evidence", 0.0, abstained=True), "systemic_webhook", "systemic"),  # abstain → wrong
        (_rep("systemic_failrate", 0.7), "coincidental", "storm"),         # false conclusion
        (_rep("coincidental", 0.6), "coincidental", "storm"),              # correct, not false
    ]
    r = evaluate_system(preds, bins=5)
    assert r["accuracy"] == 0.5                      # 2/4 correct
    assert r["false_conclusion_rate"] == 0.5         # 1 of 2 storms blamed systemic
    assert r["abstention_rate"] == 0.25
    assert r["grounding_rate"] == 1.0                # all non-abstained cite evidence
    assert r["ece"] is not None


def test_aggregate_ci():
    per = [{"accuracy": 0.8, "false_conclusion_rate": 0.1, "grounding_rate": 1.0, "abstention_rate": 0.1, "ece": 0.2},
           {"accuracy": 0.9, "false_conclusion_rate": 0.0, "grounding_rate": 1.0, "abstention_rate": 0.0, "ece": 0.1}]
    agg = aggregate(per, 0.95)
    assert 0.8 <= agg["accuracy"]["mean"] <= 0.9 and agg["accuracy"]["n"] == 2
