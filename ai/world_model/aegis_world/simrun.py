"""Drive the frozen M1 simulator and return an M2-style `Run`.

Both M5 engines need real behavioural event data from the M1 network. We import
M1's `build_network` + `generate` and wrap the output in the `aegis_repr.Run`
dataclass so the M2 segmentation/feature code can consume it unchanged. M1 is
not modified; incidents are the existing M1 scenarios, injected the same way
M3's corpus does it.
"""
from __future__ import annotations

import dataclasses

from . import _bootstrap  # noqa: F401  (side-effect: extends sys.path)

from aegis_sim.generate import Config as SimConfig, generate
from aegis_sim.network import build_network
from aegis_sim.scenarios import SCENARIOS
from aegis_repr.corpus import IncidentLabel, Run
from aegis_repr.config import CorpusConfig


def build_run(*, run_id: str, seed: int, merchants: int, events: int,
              duration_hours: float, scenario: str | None) -> Run:
    """Generate one simulated run. `scenario=None` → a clean (no-incident) run."""
    sim_cfg = SimConfig(seed=seed, merchants=merchants, tenants=1,
                        target_events=events, duration_s=duration_hours * 3600.0)
    net = build_network(sim_cfg.seed, sim_cfg.merchants, 1)
    dur_s = sim_cfg.duration_s
    incidents = SCENARIOS[scenario](net, dur_s) if scenario else []

    collected: list[dict] = []
    incidents = generate(net, incidents, sim_cfg,
                         sink=lambda ev: collected.append(dataclasses.asdict(ev)))
    labels = [IncidentLabel(id=i.id, kind=i.kind, start_s=i.start_s, end_s=i.end_s,
                            shared=i.shared, root_cause=i.root_cause,
                            affected_merchants=list(i.affected_merchants))
              for i in incidents]
    return Run(run_id=run_id, kind=(scenario or "normal"), seed=seed,
               events=collected, incidents=labels)


def repr_corpus(*, merchants: int, events: int, duration_hours: float,
                window_minutes: float, min_events_per_segment: int) -> CorpusConfig:
    """A segmentation config for the M2 windower."""
    return CorpusConfig(
        merchants=merchants, tenants=1, events_per_run=events,
        duration_hours=duration_hours, window_minutes=window_minutes,
        min_events_per_segment=min_events_per_segment, normal_runs=0,
    )
