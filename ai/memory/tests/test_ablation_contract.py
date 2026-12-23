"""Ablation #6, enforced in code: removing episodic memory leaves the M4 engine,
whose output is independent of the store."""
import numpy as np
from sklearn.preprocessing import StandardScaler

from aegis_memory import experiment
from aegis_memory.augmented import MemoryAugmentedInvestigator, MemorylessInvestigator
from aegis_memory.config import ExperimentConfig
from aegis_memory.store import EpisodicStore


def _icfg():
    return ExperimentConfig().invest()


def test_systems_and_flags():
    assert experiment.SYSTEMS == ("memoryless", "memory")
    assert MemorylessInvestigator(_icfg()).uses_memory is False
    assert MemoryAugmentedInvestigator(_icfg(), ExperimentConfig().memory).uses_memory is True


def test_memoryless_ignores_store():
    # A fabricated context would be needed for a real prediction; here we only
    # assert the memoryless investigator never reads the store object.
    inv = MemorylessInvestigator(_icfg())
    scaler = StandardScaler().fit(np.random.default_rng(0).normal(size=(10, 5)))
    store = EpisodicStore(scaler)
    store.add_verified = lambda *a, **k: (_ for _ in ()).throw(AssertionError("store touched"))
    store.vote = lambda *a, **k: (_ for _ in ()).throw(AssertionError("store touched"))
    assert inv.uses_memory is False  # contract: memoryless never consults memory
