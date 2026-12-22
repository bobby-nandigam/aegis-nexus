import numpy as np

from aegis_graph.config import AnomalyConfig, CaseMix, CorpusConfig
from aegis_graph.corpus import generate_cases
from aegis_graph.anomaly import anomaly_table

_CORPUS = CorpusConfig(merchants=30, events_per_run=8_000, window_minutes=120.0,
                       min_events_per_segment=5, systemic_size=8, storm_size=6)
_MIX = CaseMix(systemic_per_effect=1, storm=1, isolated=1)


def test_case_types_and_truth():
    cases = generate_cases(1, _MIX, _CORPUS)
    by_type = {}
    for c in cases:
        by_type.setdefault(c.case_type, []).append(c)
    assert len(by_type["systemic"]) == 3      # 1 × 3 effects
    assert len(by_type["storm"]) == 1
    assert len(by_type["isolated"]) == 1
    for c in by_type["systemic"]:
        assert c.has_shared and len(c.shared_group) >= 2
    for c in by_type["storm"] + by_type["isolated"]:
        assert not c.has_shared and len(c.shared_group) == 0


def test_systemic_targeted_merchants_are_more_anomalous():
    cases = generate_cases(1, _MIX, _CORPUS)
    sysc = next(c for c in cases if c.case_type == "systemic")
    nodes = anomaly_table(sysc, _CORPUS, AnomalyConfig())
    grp = sysc.shared_group
    mx: dict[str, float] = {}
    for n in nodes:
        mx[n.merchant] = max(mx.get(n.merchant, 0.0), n.score)
    aff = [v for m, v in mx.items() if m in grp]
    oth = [v for m, v in mx.items() if m not in grp]
    assert aff and oth
    # Targeted merchants carry a strong, coherent effect → clearly higher peaks.
    assert np.mean(aff) > np.mean(oth)
