from aegis_repr.tokenize import CLS, PAD, UNK, Vocab, event_token_str
from helpers import make_event, make_segment


def test_token_excludes_entity_ids():
    ev = make_event(error="timeout", latency_ms=400)
    ev["issuer"] = "iss3"; ev["processor"] = "proc1"; ev["dependency"] = "dep-core-rail"
    tok = event_token_str(ev)
    for ident in ("iss3", "proc1", "dep-core-rail", "m000", "evt_"):
        assert ident not in tok, f"{ident} leaked into token {tok!r}"
    assert tok.startswith("payment.initiated|")


def test_latency_and_webhook_buckets():
    assert event_token_str(make_event(latency_ms=50)).split("|")[4] == "lat0"
    assert event_token_str(make_event(latency_ms=9000)).split("|")[4] == "lat4"
    assert event_token_str(make_event()).split("|")[4] == "lat_na"
    assert event_token_str(make_event(webhook_delay_ms=500)).split("|")[5] == "wh0"
    assert event_token_str(make_event(webhook_delay_ms=120000)).split("|")[5] == "wh3"


def test_vocab_build_and_encode():
    segs = [make_segment(), make_segment(failing=True)]
    v = Vocab.build(segs)
    assert v.size >= 4
    ids = v.encode_segment(segs[0], max_len=96)
    assert len(ids) == 96
    assert ids[0] == CLS
    assert ids[-1] == PAD  # padded (segment shorter than 96)
    # a truncated segment has no padding and never a CLS beyond position 0
    long_seg = make_segment(n=200)
    v2 = Vocab.build([long_seg])
    ids2 = v2.encode_segment(long_seg, max_len=32)
    assert len(ids2) == 32 and PAD not in ids2


def test_unknown_token_maps_to_unk():
    v = Vocab.build([make_segment()])  # only CAPTURED events
    unseen = make_event("payment.failed", "FAILED", error="risk_blocked")
    assert v.encode_event(unseen) == UNK
