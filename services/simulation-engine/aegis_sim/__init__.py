"""AEGIS Nexus payment simulator.

A seeded, deterministic synthetic payment network. It emits raw payment events
in the ingest wire format (see internal/event/event.go RawEvent) and writes
hidden incident ground-truth labels to a SEPARATE file. Labels never appear in
the event stream, so no inference path can cheat. Standard library only.
"""

__all__ = ["network", "scenarios", "generate", "wire"]
__version__ = "0.1.0"
