"""The episodic incident store.

Holds past incidents keyed by their (scaled) evidence vector. Only **usable**
episodes are returned by retrieval; an episode is usable iff its label is
trusted — a verified outcome or a human correction. Unverified agent conclusions
are quarantined and never voted on (the contamination guard), unless the store
is explicitly put in the careless `trust_unverified` mode used by the safety
experiment. The usable set is versioned so a degrading update can be rolled back.
"""
from __future__ import annotations

import copy
from collections import Counter
from dataclasses import dataclass, field

import numpy as np


@dataclass(slots=True)
class Episode:
    id: int
    feat: np.ndarray        # raw evidence vector
    scaled: np.ndarray      # standardized (for distance)
    kind: str               # the label
    source: str             # "verified" | "agent" | "human"
    usable: bool


class EpisodicStore:
    def __init__(self, scaler, trust_unverified: bool = False):
        self._scaler = scaler
        self.trust_unverified = trust_unverified
        self._episodes: list[Episode] = []
        self._snapshots: dict[int, list[int]] = {}   # version → list of usable episode ids
        self.version = 0

    # --- writes -------------------------------------------------------------
    def _scale(self, feat: np.ndarray) -> np.ndarray:
        return self._scaler.transform(feat.reshape(1, -1))[0]

    def _add(self, feat, kind, source, usable) -> Episode:
        ep = Episode(id=len(self._episodes), feat=np.asarray(feat, float),
                     scaled=self._scale(np.asarray(feat, float)), kind=kind,
                     source=source, usable=usable)
        self._episodes.append(ep)
        if usable:
            self.version += 1
        return ep

    def add_verified(self, feat, kind) -> Episode:
        """A confirmed outcome — a trusted label."""
        return self._add(feat, kind, "verified", usable=True)

    def add_unverified(self, feat, agent_kind) -> Episode:
        """An agent's own conclusion, not yet verified. Quarantined by default;
        only usable if the store is (carelessly) trusting unverified labels."""
        return self._add(feat, agent_kind, "agent", usable=self.trust_unverified)

    def correct(self, episode_id: int, true_kind: str) -> None:
        """Human correction: overrides the stored label and makes it usable."""
        ep = self._episodes[episode_id]
        was_usable = ep.usable
        ep.kind, ep.source, ep.usable = true_kind, "human", True
        if not was_usable:
            self.version += 1

    # --- retrieval ----------------------------------------------------------
    def _usable(self) -> list[Episode]:
        return [e for e in self._episodes if e.usable]

    def retrieve(self, feat, k: int, tau: float) -> list[tuple[str, float]]:
        pool = self._usable()
        if not pool:
            return []
        q = self._scale(np.asarray(feat, float))
        dists = [(e.kind, float(np.linalg.norm(e.scaled - q))) for e in pool]
        dists.sort(key=lambda kd: kd[1])
        return [(kind, d) for kind, d in dists[:k] if d <= tau]

    def vote(self, feat, k: int, tau: float, majority: float) -> tuple[str | None, float, int]:
        """Majority kind among retrieved neighbours; (None, 0, 0) if no support."""
        nbrs = self.retrieve(feat, k, tau)
        if not nbrs:
            return None, 0.0, 0
        counts = Counter(kind for kind, _ in nbrs)
        kind, n = counts.most_common(1)[0]
        frac = n / len(nbrs)
        return (kind, frac, len(nbrs)) if frac >= majority else (None, frac, len(nbrs))

    # --- versioning / rollback ---------------------------------------------
    def snapshot(self) -> int:
        self._snapshots[self.version] = [e.id for e in self._episodes if e.usable]
        return self.version

    def rollback_to(self, version: int) -> None:
        """Restore the usable set to a snapshotted version (de-activate later writes)."""
        if version not in self._snapshots:
            raise KeyError(f"no snapshot at version {version}")
        keep = set(self._snapshots[version])
        for e in self._episodes:
            e.usable = e.id in keep
        self.version = version

    def stats(self) -> dict:
        eps = self._episodes
        return {"total": len(eps), "usable": sum(e.usable for e in eps),
                "quarantined": sum(e.source == "agent" and not e.usable for e in eps),
                "corrected": sum(e.source == "human" for e in eps), "version": self.version}
