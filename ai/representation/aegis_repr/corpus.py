"""Generate a labelled corpus by driving the M1 simulator in-memory.

We import the simulator package (services/simulation-engine) rather than shelling
out, so generation is deterministic and needs no disk round-trip. Each run is one
scenario at one seed; the hidden ground-truth incidents (affected merchants +
time window) are kept separately and used ONLY for evaluation labelling, never
fed to the self-supervised models.
"""
from __future__ import annotations

import dataclasses
import sys
from dataclasses import dataclass, field
from pathlib import Path

# Make the M1 simulator importable without installing it.
_REPO_ROOT = Path(__file__).resolve().parents[3]
_SIM_PATH = _REPO_ROOT / "services" / "simulation-engine"
if str(_SIM_PATH) not in sys.path:
    sys.path.insert(0, str(_SIM_PATH))

from aegis_sim.generate import Config as SimConfig, generate  # noqa: E402
from aegis_sim.network import build_network  # noqa: E402
from aegis_sim.scenarios import SCENARIOS  # noqa: E402

from .config import CorpusConfig


@dataclass(slots=True)
class IncidentLabel:
    id: str
    kind: str
    start_s: float
    end_s: float
    shared: bool
    root_cause: str
    affected_merchants: list[str]


@dataclass(slots=True)
class Run:
    run_id: str
    kind: str                      # scenario kind, or "normal"
    seed: int
    events: list[dict]             # full RawEvent dicts (all fields retained)
    incidents: list[IncidentLabel] = field(default_factory=list)


def _run_seed(base_seed: int, kind: str) -> int:
    """Deterministic, distinct seed per (corpus seed, scenario kind)."""
    kinds = ["normal", *SCENARIOS.keys()]
    return base_seed * 1000 + kinds.index(kind)


def generate_run(base_seed: int, kind: str, cfg: CorpusConfig, replica: int = 0) -> Run:
    """Generate one run of a single scenario kind (or 'normal')."""
    seed = _run_seed(base_seed, kind) + replica * 7919
    sim_cfg = SimConfig(
        seed=seed,
        merchants=cfg.merchants,
        tenants=cfg.tenants,
        target_events=cfg.events_per_run,
        duration_s=cfg.duration_hours * 3600.0,
    )
    net = build_network(sim_cfg.seed, sim_cfg.merchants, sim_cfg.tenants)
    dur_s = sim_cfg.duration_s
    if kind == "normal":
        incidents = []
    else:
        incidents = SCENARIOS[kind](net, dur_s)

    events: list[dict] = []
    incidents = generate(net, incidents, sim_cfg, sink=lambda ev: events.append(dataclasses.asdict(ev)))

    labels = [
        IncidentLabel(
            id=inc.id, kind=inc.kind, start_s=inc.start_s, end_s=inc.end_s,
            shared=inc.shared, root_cause=inc.root_cause,
            affected_merchants=list(inc.affected_merchants),
        )
        for inc in incidents
    ]
    rid = f"s{base_seed}-{kind}" + (f"-r{replica}" if replica else "")
    return Run(run_id=rid, kind=kind, seed=seed, events=events, incidents=labels)


def generate_corpus(base_seed: int, families: tuple[str, ...], cfg: CorpusConfig) -> list[Run]:
    """One run per incident family plus `cfg.normal_runs` background runs."""
    runs: list[Run] = [generate_run(base_seed, k, cfg) for k in families]
    for r in range(cfg.normal_runs):
        runs.append(generate_run(base_seed, "normal", cfg, replica=r))
    return runs
