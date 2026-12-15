import pytest

from wearable_icp.trust import (
    AUTH_OVERHEAD,
    COMMAND,
    HEADER,
    Channel,
    FrameRejected,
    overhead_percent,
)

KEY = bytes(range(32))


def pair(**kwargs):
    options = {"device": 7, "epoch": 1} | kwargs
    return Channel(KEY, **options), Channel(KEY, **options)


def test_round_trip_and_overhead():
    sender, receiver = pair()
    frame = sender.seal(b"hrv=0.1", now_ms=1000)
    assert receiver.open(frame, now_ms=1200) == b"hrv=0.1"
    assert len(frame) == HEADER.size + 7 + AUTH_OVERHEAD
    assert AUTH_OVERHEAD == 28


def test_payload_is_encrypted_and_frames_differ():
    sender, _ = pair()
    first, second = (sender.seal(b"same reading", now_ms=0) for _ in range(2))
    assert b"same reading" not in first
    assert first[16:-16] != second[16:-16]


def test_any_modified_byte_is_rejected():
    sender, receiver = pair()
    frame = bytearray(sender.seal(b"level=0.4", now_ms=0))
    for i in range(len(frame)):
        frame[i] ^= 0x80
        with pytest.raises(FrameRejected):
            receiver.open(bytes(frame), now_ms=0)
        frame[i] ^= 0x80
    assert receiver.open(bytes(frame), now_ms=0) == b"level=0.4"


def test_replayed_and_stale_frames_are_rejected():
    sender, receiver = pair()
    old, new = sender.seal(b"a", now_ms=0), sender.seal(b"b", now_ms=0)
    receiver.open(new, now_ms=0)
    with pytest.raises(FrameRejected, match="replayed"):
        receiver.open(new, now_ms=0)
    with pytest.raises(FrameRejected, match="replayed"):
        receiver.open(old, now_ms=0)
    with pytest.raises(FrameRejected, match="timestamp"):
        receiver.open(sender.seal(b"c", now_ms=0), now_ms=60_000)


def test_telemetry_cannot_be_used_as_a_command():
    telemetry, _ = pair()
    _, command = pair(frame_type=COMMAND)
    with pytest.raises(FrameRejected):
        command.open(telemetry.seal(b"level=1", now_ms=0), now_ms=0)


def test_keys_change_with_the_epoch():
    sender, _ = pair(epoch=1)
    _, receiver = pair(epoch=2)
    with pytest.raises(FrameRejected):
        receiver.open(sender.seal(b"x", now_ms=0), now_ms=0)


def test_short_frames_are_rejected():
    _, receiver = pair()
    with pytest.raises(FrameRejected):
        receiver.open(b"", now_ms=0)


def test_overhead_matches_the_published_curve():
    assert overhead_percent(8) == 350
    assert overhead_percent(2048) < 2
