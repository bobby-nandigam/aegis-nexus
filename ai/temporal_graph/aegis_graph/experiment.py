"""Run the full M3 experiment: cases → anomaly → graph → GNN → detect → evaluate.

Cases are split train/test (stratified by case type). The GNN (DGI) and every
system's edge threshold are fit on TRAIN only and applied to TEST. Ablation #2 is
the per-seed delta of graph_gnn − graph_raw. Every number comes from a run.
"""
from __future__ import annotations

import math

import torch
from aegis_repr.features import N_FEATURES
from aegis_repr.seeding import set_all_seeds

from .anomaly import anomaly_table
from .config import ExperimentConfig
from .corpus import generate_cases
from .detect import (ABLATED_SYSTEM, LEARNED_SYSTEM, SYSTEMS, affinities,
                     calibrate_tau, detect_groups)
from .evaluate import METRICS, aggregate, evaluate_system
from .gnn import normalize_adj, train_dgi
from .graph import build_merchant_graph


def _stratified_split(cases, frac: float = 0.5):
    by_type: dict[str, list[int]] = {}
    for i, c in enumerate(cases):
        by_type.setdefault(c.case_type, []).append(i)
    train, test = [], []
    for _t, idxs in sorted(by_type.items()):
        k = math.ceil(frac * len(idxs))
        train += idxs[:k]
        test += idxs[k:]
    return sorted(train), sorted(test)


def _embed_all(model, gds):
    Z = []
    for gd in gds:
        if gd.X.shape[0] >= 1:
            Z.append(model.embed(torch.tensor(gd.X, dtype=torch.float32), normalize_adj(gd.A)))
        else:
            Z.append(gd.X.reshape(0, 0))
    return Z


def run_one_seed(seed: int, cfg: ExperimentConfig, log=print) -> dict:
    set_all_seeds(seed)
    cases = generate_cases(seed, cfg.mix, cfg.corpus)
    node_lists = [anomaly_table(c, cfg.corpus, cfg.anomaly) for c in cases]
    gds = [build_merchant_graph(nodes, cfg.graph) for nodes in node_lists]
    train_idx, test_idx = _stratified_split(cases)

    train_graphs = [(torch.tensor(gds[i].X, dtype=torch.float32), normalize_adj(gds[i].A))
                    for i in train_idx if gds[i].X.shape[0] >= 2]
    model = train_dgi(train_graphs, N_FEATURES, cfg.gnn, seed)
    Z = _embed_all(model, gds)

    affs = [affinities(node_lists[i], gds[i], Z[i]) for i in range(len(cases))]

    taus = {}
    for name in SYSTEMS:
        tr = [(affs[i][name], gds[i].merchants) for i in train_idx]
        truths = [cases[i].has_shared for i in train_idx]
        taus[name] = calibrate_tau(tr, truths, cfg.graph.min_community)

    results = {}
    for name in SYSTEMS:
        preds, truths = [], []
        for i in test_idx:
            ph, pg = detect_groups(affs[i][name], gds[i].merchants, taus[name], cfg.graph.min_community)
            preds.append((ph, pg, cases[i].case_type))
            truths.append((cases[i].has_shared, cases[i].shared_group, cases[i].case_type))
        results[name] = evaluate_system(preds, truths)

    test_types: dict[str, int] = {}
    for i in test_idx:
        test_types[cases[i].case_type] = test_types.get(cases[i].case_type, 0) + 1
    log(f"  seed {seed}: {len(cases)} cases ({len(train_idx)} train / {len(test_idx)} test); "
        f"test types={test_types}; taus={ {k: round(v,2) for k,v in taus.items()} }")
    return {"seed": seed, "n_train": len(train_idx), "n_test": len(test_idx),
            "test_types": test_types, "taus": taus, "systems": results}


def run_experiment(cfg: ExperimentConfig, log=print) -> dict:
    log(f"M3 experiment: seeds={list(cfg.seeds)}, min_community={cfg.graph.min_community}")
    per_seed = [run_one_seed(s, cfg, log) for s in cfg.seeds]

    aggregates = {name: aggregate([ps["systems"][name] for ps in per_seed], cfg.eval.ci_confidence)
                  for name in SYSTEMS}

    from .evaluate import _ci
    ablation = {}
    for m in METRICS:
        deltas = []
        for ps in per_seed:
            a = ps["systems"][LEARNED_SYSTEM].get(m)
            b = ps["systems"][ABLATED_SYSTEM].get(m)
            deltas.append(None if (a is None or b is None) else a - b)
        ablation[m] = _ci(deltas, cfg.eval.ci_confidence)

    return {"config": cfg.to_dict(), "per_seed": per_seed,
            "aggregates": aggregates, "ablation_gnn_vs_raw": ablation}
