from aegis_repr.config import CorpusConfig
from aegis_repr.corpus import IncidentLabel, Run
from aegis_repr.segment import NORMAL, segment_run
from helpers import make_event


def _run_with(events, incidents):
    return Run(run_id="t", kind="issuer_degradation", seed=0, events=events, incidents=incidents)


def test_windowing_and_min_events():
    cfg = CorpusConfig(window_minutes=60.0, min_events_per_segment=5)
    # 6 events in window 0 for m000, 3 in window 0 for m001 (dropped as sparse).
    evs = [make_event(seq=i, ts="2026-01-01T00:10:00.000Z", merchant="m000") for i in range(6)]
    evs += [make_event(seq=i, ts="2026-01-01T00:20:00.000Z", merchant="m001") for i in range(3)]
    segs = segment_run(_run_with(evs, []), cfg)
    assert len(segs) == 1
    assert segs[0].merchant == "m000" and segs[0].label == NORMAL


def test_incident_labelling_by_overlap_and_membership():
    cfg = CorpusConfig(window_minutes=60.0, min_events_per_segment=3)
    # window 1 = [3600, 7200). Incident covers [3600, 7200) and affects m000 only.
    evs = [make_event(seq=i, ts="2026-01-01T01:10:00.000Z", merchant="m000") for i in range(5)]
    evs += [make_event(seq=i, ts="2026-01-01T01:10:00.000Z", merchant="m001") for i in range(5)]
    inc = IncidentLabel(id="inc", kind="issuer_degradation", start_s=3600.0, end_s=7200.0,
                        shared=True, root_cause="x", affected_merchants=["m000"])
    segs = {s.merchant: s for s in segment_run(_run_with(evs, [inc]), cfg)}
    assert segs["m000"].label == "issuer_degradation" and segs["m000"].shared is True
    assert segs["m001"].label == NORMAL  # not an affected merchant


def test_no_overlap_means_normal():
    cfg = CorpusConfig(window_minutes=60.0, min_events_per_segment=3)
    evs = [make_event(seq=i, ts="2026-01-01T00:10:00.000Z", merchant="m000") for i in range(5)]
    inc = IncidentLabel(id="inc", kind="issuer_degradation", start_s=7200.0, end_s=10800.0,
                        shared=True, root_cause="x", affected_merchants=["m000"])
    segs = segment_run(_run_with(evs, [inc]), cfg)
    assert segs[0].label == NORMAL  # incident is in a later window
