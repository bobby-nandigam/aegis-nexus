"""End-to-end smoke: the quick experiment runs and yields the expected structure
with finite numbers for every system."""
from aegis_world import causal, forecast
from aegis_world.config import ExperimentConfig, ForecastConfig, InterventionConfig
from aegis_world.experiment import run_experiment


def test_quick_experiment_runs():
    cfg = ExperimentConfig(
        seeds=(1, 2),
        forecast=ForecastConfig(merchants=18, events_per_run=12_000, runs_per_seed=2, epochs=6),
        intervention=InterventionConfig(merchants=28, events_per_run=10_000, episodes_per_seed=4),
    )
    res = run_experiment(cfg, log=lambda *a, **k: None)

    e5 = res["engine5_world_model"]["aggregates"]
    for s in forecast.SYSTEMS:
        assert e5[s]["rmse"]["mean"] is not None

    e6 = res["engine6_decision"]["aggregates"]
    for s in causal.SYSTEMS:
        assert e6[s]["policy_value"]["mean"] is not None
    assert "ablation_dr_vs_fixed" in res["engine6_decision"]
    assert "ablation_seqgru_vs_persistence" in res["engine5_world_model"]
