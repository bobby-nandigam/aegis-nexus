"""Generate M3 cases by driving the M1 simulator with M3-local incidents.

M1 stays frozen: we import its network builder and event generator and inject our
own targeted incidents (m3_scenarios). Each case carries its ground-truth sharing
situation; the detector is never told the incident window or the routing ids.
"""
from __future__ import annotations

import dataclasses

from aegis_sim.generate import Config as SimConfig, generate  # noqa: E402
from aegis_sim.network import build_network  # noqa: E402
from aegis_repr.corpus import IncidentLabel, Run  # noqa: E402
from aegis_repr.config import CorpusConfig as _ReprCorpus  # noqa: E402

from . import m3_scenarios as S
from .config import SYSTEMIC_EFFECTS, CorpusConfig
from dataclasses import dataclass


def _repr_corpus(cfg: CorpusConfig) -> _ReprCorpus:
    """Map M3 corpus settings onto the M2 segmentation config."""
    return _ReprCorpus(
        merchants=cfg.merchants, tenants=1, events_per_run=cfg.events_per_run,
        duration_hours=cfg.duration_hours, window_minutes=cfg.window_minutes,
        min_events_per_segment=cfg.min_events_per_segment, normal_runs=0,
    )


@dataclass(slots=True)
class Case:
    run: Run
    case_type: str                 # "systemic" | "storm" | "isolated"
    has_shared: bool
    shared_group: frozenset[str]   # ground-truth merchants sharing one cause (empty if none)
    root_cause: str


_TYPE_SEED = {"systemic": 0, "storm": 1, "isolated": 2}


def _generate(base_seed: int, case_type: str, replica: int, cfg: CorpusConfig, builder):
    seed = base_seed * 100_000 + _TYPE_SEED[case_type] * 1000 + replica * 7
    sim_cfg = SimConfig(seed=seed, merchants=cfg.merchants, tenants=1,
                        target_events=cfg.events_per_run, duration_s=cfg.duration_hours * 3600.0)
    net = build_network(sim_cfg.seed, sim_cfg.merchants, 1)
    incidents, has_shared = builder(net, sim_cfg.duration_s, net.rng)

    events: list[dict] = []
    incidents = generate(net, incidents, sim_cfg, sink=lambda ev: events.append(dataclasses.asdict(ev)))
    labels = [IncidentLabel(id=i.id, kind=i.kind, start_s=i.start_s, end_s=i.end_s,
                            shared=i.shared, root_cause=i.root_cause,
                            affected_merchants=list(i.affected_merchants)) for i in incidents]
    run = Run(run_id=f"s{base_seed}-{case_type}-{replica}", kind=case_type, seed=seed,
              events=events, incidents=labels)

    if has_shared:
        group = frozenset().union(*[set(i.affected_merchants) for i in incidents]) if incidents else frozenset()
        cause = incidents[0].root_cause if incidents else "none"
    else:
        group, cause = frozenset(), "; ".join({i.root_cause for i in incidents}) or "none"
    return Case(run, case_type, has_shared, group, cause)


def generate_cases(base_seed: int, mix, cfg: CorpusConfig) -> list[Case]:
    cases: list[Case] = []
    r = 0
    for effect in SYSTEMIC_EFFECTS:
        for _ in range(mix.systemic_per_effect):
            cases.append(_generate(base_seed, "systemic", r, cfg,
                                   lambda net, d, rng, e=effect: S.systemic(net, d, rng, cfg.systemic_size, e)))
            r += 1
    for _ in range(mix.storm):
        cases.append(_generate(base_seed, "storm", r, cfg,
                               lambda net, d, rng: S.storm(net, d, rng, cfg.storm_size)))
        r += 1
    for _ in range(mix.isolated):
        cases.append(_generate(base_seed, "isolated", r, cfg, S.isolated))
        r += 1
    return cases
