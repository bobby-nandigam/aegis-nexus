from aegis_investigate.config import INSUFFICIENT, ReasonerConfig
from aegis_investigate.evidence import ALL_TOOLS
from aegis_investigate.reasoner import AblatedReasoner, SingleShotReasoner, StructuredReasoner
from helpers import isolated_ctx, storm_ctx, systemic_ctx

_CFG = ReasonerConfig()


def test_evidence_separates_systemic_from_storm():
    sysc, storm = systemic_ctx("latency"), storm_ctx()
    assert ALL_TOOLS["agreement"](sysc).value > 0.9      # coherent
    assert ALL_TOOLS["agreement"](storm).value < 0.4     # incoherent
    assert ALL_TOOLS["breadth"](sysc).value >= 0.15      # broad (≥ breadth_systemic)
    assert ALL_TOOLS["dominant_effect"](sysc).value == 0.0  # latency code


def test_structured_identifies_systemic_effect():
    for effect, code in [("latency", "systemic_latency"), ("failrate", "systemic_failrate"),
                         ("webhook", "systemic_webhook")]:
        rep = StructuredReasoner(_CFG).investigate(systemic_ctx(effect))
        assert rep.hypothesis == code
        assert rep.cited_evidence and not rep.abstained


def test_structured_rejects_storm_as_coincidental():
    rep = StructuredReasoner(_CFG).investigate(storm_ctx())
    assert rep.hypothesis == "coincidental"
    assert rep.contradictions  # recorded the breadth-vs-agreement contradiction


def test_structured_calls_isolated_a_merchant_regression():
    rep = StructuredReasoner(_CFG).investigate(isolated_ctx())
    assert rep.hypothesis == "merchant_regression"


def test_ablated_blames_systemic_on_storm():
    # The breadth-only ablation cannot tell a storm from a systemic incident.
    rep = AblatedReasoner(_CFG).investigate(storm_ctx())
    assert rep.hypothesis.startswith("systemic")


def test_single_shot_fits_and_predicts():
    train = [systemic_ctx("latency"), storm_ctx(seed=1), isolated_ctx()]
    labels = ["systemic_latency", "coincidental", "merchant_regression"]
    r = SingleShotReasoner().fit(train, labels)
    rep = r.investigate(systemic_ctx("latency"))
    assert rep.hypothesis in labels and 0.0 <= rep.confidence <= 1.0
    assert rep.cited_evidence
