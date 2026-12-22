"""Run the full M2 experiment: data → train → embed → evaluate → ablation.

Produces a results dict consumed by report.py. Every number here comes from an
actual run; nothing is hard-coded. Ablation #1 ("no learned representation") is
computed as the per-seed delta of each learned system against the baseline, since
removing the learned encoder reduces the system to exactly that baseline.
"""
from __future__ import annotations

from .config import ALL_FAMILIES, ExperimentConfig
from .corpus import generate_corpus
from .embed import BaselineEmbedder, CombinedEmbedder, NeuralEmbedder, SurpriseEmbedder
from .evaluate import METRICS, aggregate, evaluate_embedding
from .seeding import set_all_seeds
from .segment import segment_corpus
from .split import split_family, split_temporal, train_families
from .tokenize import Vocab
from .train import train_contrastive, train_masked

LEARNED_SYSTEMS = ("masked", "contrastive", "masked_surprise", "masked_combined")
ALL_SYSTEMS = ("baseline", *LEARNED_SYSTEMS)


def _label_distribution(segments) -> dict[str, int]:
    dist: dict[str, int] = {}
    for s in segments:
        dist[s.label] = dist.get(s.label, 0) + 1
    return dict(sorted(dist.items()))


def run_one_seed(seed: int, cfg: ExperimentConfig, log=print) -> dict:
    set_all_seeds(seed)
    corpus = generate_corpus(seed, ALL_FAMILIES, cfg.corpus)
    segs = segment_corpus(corpus, cfg.corpus)

    if cfg.split == "family":
        train_segs, eval_segs = split_family(segs, cfg.heldout_families)
    elif cfg.split == "temporal":
        n_windows = round(cfg.corpus.duration_hours * 60.0 / cfg.corpus.window_minutes)
        train_segs, eval_segs = split_temporal(segs, cfg.temporal_train_frac, n_windows)
    else:
        raise ValueError(f"unknown split {cfg.split!r}")

    vocab = Vocab.build(train_segs)
    log(f"  seed {seed}: {len(segs)} segs → {len(train_segs)} train / {len(eval_segs)} eval; vocab={vocab.size}")

    embedders = {"baseline": BaselineEmbedder().fit(train_segs)}
    masked = train_masked(vocab, train_segs, cfg.model, seed)
    contrastive = train_contrastive(vocab, train_segs, cfg.model, seed)
    embedders["masked"] = NeuralEmbedder(masked, vocab, cfg.model.max_len, "masked")
    embedders["contrastive"] = NeuralEmbedder(contrastive, vocab, cfg.model.max_len, "contrastive")
    embedders["masked_surprise"] = SurpriseEmbedder(masked, vocab, cfg.model.max_len).fit(train_segs)
    embedders["masked_combined"] = CombinedEmbedder(masked, vocab, cfg.model.max_len).fit(train_segs)

    eval_labels = [s.label for s in eval_segs]
    results = {}
    for name, emb in embedders.items():
        X = emb.embed(eval_segs)
        results[name] = evaluate_embedding(X, eval_labels, cfg.eval.knn_k, seed)

    return {
        "seed": seed,
        "n_train": len(train_segs),
        "n_eval": len(eval_segs),
        "vocab_size": vocab.size,
        "eval_label_distribution": _label_distribution(eval_segs),
        "systems": results,
    }


def run_experiment(cfg: ExperimentConfig, log=print) -> dict:
    log(f"M2 experiment: split={cfg.split}, seeds={list(cfg.seeds)}, "
        f"heldout={list(cfg.heldout_families)}")
    per_seed = [run_one_seed(s, cfg, log) for s in cfg.seeds]

    # Aggregate each system across seeds.
    aggregates = {}
    for name in ALL_SYSTEMS:
        aggregates[name] = aggregate([ps["systems"][name] for ps in per_seed], cfg.eval.ci_confidence)

    # Ablation #1: learned system minus baseline, per metric, per seed → CI.
    ablation = {}
    for name in LEARNED_SYSTEMS:
        deltas = {}
        for m in METRICS:
            vals = []
            for ps in per_seed:
                a, b = ps["systems"][name].get(m), ps["systems"]["baseline"].get(m)
                vals.append(None if (a is None or b is None) else a - b)
            deltas[m] = vals
        from .evaluate import _ci
        ablation[name] = {m: _ci(deltas[m], cfg.eval.ci_confidence) for m in METRICS}

    return {
        "config": cfg.to_dict(),
        "train_families": train_families(cfg.heldout_families),
        "heldout_families": list(cfg.heldout_families),
        "per_seed": per_seed,
        "aggregates": aggregates,
        "ablation_vs_baseline": ablation,
    }
