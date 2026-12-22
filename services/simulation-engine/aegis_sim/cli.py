"""Command-line entry point for the AEGIS Nexus simulator.

Examples:
    # Write 100k events + hidden labels to disk (shared-dependency incident):
    python -m aegis_sim.cli --events 100000 --mode known \
        --scenario shared_dependency_failure --out data/events.ndjson \
        --labels data/labels.json

    # Generate and stream straight into the ingest API in batches:
    python -m aegis_sim.cli --events 100000 --ingest-url http://localhost:8080 \
        --service-token "$SERVICE_TOKEN"
"""
from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.request
from pathlib import Path

from .generate import Config, generate
from .network import build_network
from .scenarios import build_incidents


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="AEGIS Nexus payment network simulator")
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--merchants", type=int, default=100)
    p.add_argument("--tenants", type=int, default=1)
    p.add_argument("--events", type=int, default=100_000, help="target event count")
    p.add_argument("--duration-hours", type=float, default=24.0)
    p.add_argument("--mode", default="known",
                   choices=["normal", "known", "unknown", "multiple", "delayed", "adversarial"])
    p.add_argument("--scenario", default="shared_dependency_failure",
                   help="scenario name for known/unknown modes")
    p.add_argument("--out", default="", help="NDJSON output path for events")
    p.add_argument("--labels", default="", help="JSON output path for hidden ground-truth labels")
    p.add_argument("--ingest-url", default="", help="if set, POST batches to this ingest API base URL")
    p.add_argument("--service-token", default="", help="X-Service-Token for the ingest API")
    p.add_argument("--batch", type=int, default=1000)
    args = p.parse_args(argv)

    cfg = Config(
        seed=args.seed, merchants=args.merchants, tenants=args.tenants,
        target_events=args.events, duration_s=args.duration_hours * 3600.0,
    )
    net = build_network(cfg.seed, cfg.merchants, cfg.tenants)
    incidents = build_incidents(net, args.mode, args.scenario, cfg.duration_s)

    out_f = open(args.out, "w") if args.out else None
    sender = _Sender(args.ingest_url, args.service_token, args.batch) if args.ingest_url else None

    count = {"n": 0}
    t_start = time.time()

    def sink(ev):
        count["n"] += 1
        obj = ev.to_json_obj()
        if out_f:
            out_f.write(json.dumps(obj, separators=(",", ":")) + "\n")
        if sender:
            sender.add(obj)

    incidents = generate(net, incidents, cfg, sink)

    if out_f:
        out_f.close()
    ingest_summary = sender.flush() if sender else None

    # Labels: ground truth, written to a SEPARATE file. Never mixed with events.
    labels = {
        "seed": cfg.seed,
        "mode": args.mode,
        "scenario": args.scenario if args.mode in ("known", "unknown") else None,
        "merchants": cfg.merchants,
        "tenants": cfg.tenants,
        "duration_s": cfg.duration_s,
        "epoch": "2026-01-01T00:00:00Z",
        "incidents": [inc.label() for inc in incidents],
    }
    if args.labels:
        Path(args.labels).write_text(json.dumps(labels, indent=2))

    dt = time.time() - t_start
    print(json.dumps({
        "events": count["n"],
        "incidents": len(incidents),
        "affected_merchants": sorted({m for inc in incidents for m in inc.affected_merchants}),
        "seconds": round(dt, 2),
        "events_per_s": round(count["n"] / dt) if dt else None,
        "out": args.out or None,
        "labels": args.labels or None,
        "ingest": ingest_summary,
    }, indent=2), file=sys.stderr)
    return 0


class _Sender:
    """Batches events and POSTs them to the ingest API."""

    def __init__(self, base_url: str, token: str, batch: int):
        self.url = base_url.rstrip("/") + "/v1/ingest"
        self.token = token
        self.batch = batch
        self.buf: list[dict] = []
        self.totals = {"received": 0, "inserted": 0, "rejected": 0, "skipped": 0, "batches": 0}

    def add(self, obj: dict) -> None:
        self.buf.append(obj)
        if len(self.buf) >= self.batch:
            self._post()

    def flush(self) -> dict:
        if self.buf:
            self._post()
        return self.totals

    def _post(self) -> None:
        body = json.dumps({"events": self.buf}).encode()
        req = urllib.request.Request(self.url, data=body, method="POST")
        req.add_header("Content-Type", "application/json")
        if self.token:
            req.add_header("X-Service-Token", self.token)
        with urllib.request.urlopen(req, timeout=60) as resp:
            res = json.loads(resp.read())["result"]
        for k in ("received", "inserted", "rejected", "skipped"):
            self.totals[k] += res[k]
        self.totals["batches"] += 1
        self.buf.clear()


if __name__ == "__main__":
    raise SystemExit(main())
