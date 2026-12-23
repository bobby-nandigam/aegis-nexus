"""Stream construction determinism + end-to-end experiment smoke."""
from aegis_graph.config import CaseMix, CorpusConfig

from aegis_memory import experiment
from aegis_memory.config import ExperimentConfig
from aegis_memory.evaluate import METRICS
from aegis_memory.stream import build_stream


def _quick_cfg():
    return ExperimentConfig(
        seeds=(1,),
        mix=CaseMix(systemic_per_effect=2, storm=3, isolated=3),
        corpus=CorpusConfig(merchants=25, events_per_run=7_000, window_minutes=180.0,
                            systemic_size=7, storm_size=5))


def test_stream_deterministic_and_recurs():
    cfg = _quick_cfg()
    a = build_stream(1, cfg)
    b = build_stream(1, cfg)
    assert [i.label for i in a.items] == [i.label for i in b.items]
    assert [i.verified for i in a.items] == [i.verified for i in b.items]
    # Recurrence: at least one incident family appears more than once.
    from collections import Counter
    counts = Counter(i.label for i in a.items)
    assert max(counts.values()) > 1


def test_experiment_smoke():
    res = experiment.run_experiment(_quick_cfg(), log=lambda *a, **k: None)
    for s in experiment.SYSTEMS:
        for m in METRICS:
            assert m in res["aggregates"][s]
    assert "ablation_memory_vs_memoryless" in res
    assert "safety" in res and "guard" in res["safety"]
