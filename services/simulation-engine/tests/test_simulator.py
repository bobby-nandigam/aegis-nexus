"""Tests for the AEGIS Nexus simulator. Standard-library unittest (no pip deps).

Run from services/simulation-engine/:
    python -m unittest discover -s tests -v
"""
import json
import unittest

from aegis_sim.generate import Config, generate
from aegis_sim.network import build_network, METHODS
from aegis_sim.scenarios import build_incidents

ALLOWED_KEYS = {
    "id", "tenant", "merchant", "type", "method", "currency", "status", "ts",
    "seq", "amount_minor", "issuer", "processor", "prev_status", "retry",
    "error", "dependency", "latency_ms", "webhook_delay_ms",
}
REQUIRED_KEYS = {"id", "tenant", "merchant", "type", "method", "currency", "status", "ts", "seq"}


def run(seed=42, events=4000, mode="known", scenario="shared_dependency_failure",
        merchants=50, tenants=1):
    cfg = Config(seed=seed, merchants=merchants, tenants=tenants,
                 target_events=events, duration_s=24 * 3600.0)
    net = build_network(cfg.seed, cfg.merchants, cfg.tenants)
    incidents = build_incidents(net, mode, scenario, cfg.duration_s)
    collected = []
    incidents = generate(net, incidents, cfg, lambda ev: collected.append(ev.to_json_obj()))
    return collected, incidents


class TestDeterminism(unittest.TestCase):
    def test_same_seed_identical_output(self):
        a, la = run(seed=7)
        b, lb = run(seed=7)
        self.assertEqual([json.dumps(x, sort_keys=True) for x in a],
                         [json.dumps(x, sort_keys=True) for x in b],
                         "same seed must produce byte-identical events")
        self.assertEqual([i.label() for i in la], [i.label() for i in lb])

    def test_different_seed_differs(self):
        a, _ = run(seed=1)
        b, _ = run(seed=2)
        self.assertNotEqual([json.dumps(x, sort_keys=True) for x in a],
                            [json.dumps(x, sort_keys=True) for x in b])


class TestNoLabelLeakage(unittest.TestCase):
    def test_events_contain_no_incident_labels(self):
        events, incidents = run(mode="known", scenario="shared_dependency_failure")
        self.assertTrue(incidents, "scenario should produce at least one incident")
        # Collect every token that identifies an incident or its cause.
        forbidden = set()
        for inc in incidents:
            forbidden.add(inc.id)
            forbidden.add(inc.kind)
            forbidden.add(inc.root_cause)
            if inc.dependency:
                # dependency id MAY legitimately appear as a routing field; the
                # leak we guard against is incident identity / cause text.
                pass
        blob = json.dumps(events)
        for token in forbidden:
            self.assertNotIn(token, blob,
                             f"incident label leaked into event stream: {token!r}")

    def test_only_allowed_wire_keys(self):
        events, _ = run()
        for ev in events:
            keys = set(ev.keys())
            self.assertTrue(keys <= ALLOWED_KEYS, f"unexpected keys: {keys - ALLOWED_KEYS}")
            self.assertTrue(REQUIRED_KEYS <= keys, f"missing required keys: {REQUIRED_KEYS - keys}")
            self.assertIn(ev["method"], METHODS)
            self.assertNotIn("amount", ev, "exact 'amount' must not be a separate PII field")


class TestVolumeAndEffect(unittest.TestCase):
    def test_reaches_target_and_marks_affected(self):
        target = 6000
        events, incidents = run(events=target, mode="known",
                                scenario="shared_dependency_failure")
        self.assertGreaterEqual(len(events), target)
        self.assertLess(len(events), target + 50, "should stop close to target")
        shared = [i for i in incidents if i.shared]
        self.assertTrue(shared and shared[0].affected_merchants,
                        "a shared incident must affect >=1 merchant")

    def test_unrelated_correlated_is_not_shared(self):
        _, incidents = run(mode="adversarial")
        self.assertTrue(incidents)
        self.assertTrue(all(not i.shared for i in incidents),
                        "adversarial scenario incidents must be labelled shared=False")

    def test_multi_tenant_partitions_merchants(self):
        events, _ = run(merchants=40, tenants=4)
        tenants = {ev["tenant"] for ev in events}
        self.assertEqual(tenants, {f"tenant-{i:02d}" for i in range(4)})


if __name__ == "__main__":
    unittest.main()
