"""Authenticated and encrypted telemetry frames (Section 3.4).

    header (4) | sequence (4) | timestamp (8) | ciphertext (n) | tag (16)

Encrypt-then-MAC: AES-CTR for the payload, then HMAC-SHA-256 over the whole
frame, truncated to 16 bytes. The CTR nonce is the sequence number and the
timestamp, so a sequence number must never repeat within one mission epoch.
Device, epoch and direction are part of the key derivation.
"""

import hmac
import struct
from hashlib import sha256

from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

TAG_BYTES = 16
HEADER = struct.Struct(">HH")  # device, frame type
FRESHNESS = struct.Struct(">Iq")  # sequence, timestamp in milliseconds
AUTH_OVERHEAD = TAG_BYTES + FRESHNESS.size
TELEMETRY, COMMAND = 1, 2


class FrameRejected(ValueError):
    """The frame is forged, modified, replayed or too old."""


class Channel:
    """One direction of the link between two parties that share an epoch key."""

    def __init__(self, master: bytes, device: int, epoch: int, frame_type: int = TELEMETRY):
        context = struct.pack(">HIH", device, epoch, frame_type)
        self._encryption_key = hmac.new(master, b"enc" + context, sha256).digest()[:16]
        self._mac_key = hmac.new(master, b"mac" + context, sha256).digest()
        self._header = HEADER.pack(device, frame_type)
        self._sent = 0
        self._last_accepted = 0

    def _crypt(self, freshness: bytes, data: bytes) -> bytes:
        # 12 unique bytes per frame, followed by a 4-byte block counter.
        initial = freshness + bytes(4)
        stream = Cipher(algorithms.AES(self._encryption_key), modes.CTR(initial)).encryptor()
        return stream.update(data) + stream.finalize()

    def _tag(self, body: bytes) -> bytes:
        return hmac.new(self._mac_key, body, sha256).digest()[:TAG_BYTES]

    def seal(self, payload: bytes, now_ms: int) -> bytes:
        """Encrypt and authenticate one payload."""
        self._sent += 1
        freshness = FRESHNESS.pack(self._sent, now_ms)
        body = self._header + freshness + self._crypt(freshness, payload)
        return body + self._tag(body)

    def open(self, frame: bytes, now_ms: int, max_age_ms: int = 5000) -> bytes:
        """Verify, check freshness, decrypt."""
        if len(frame) < HEADER.size + AUTH_OVERHEAD:
            raise FrameRejected("frame is too short")
        body, tag = frame[:-TAG_BYTES], frame[-TAG_BYTES:]
        if not hmac.compare_digest(self._tag(body), tag):
            raise FrameRejected("authentication failed")
        if body[: HEADER.size] != self._header:
            raise FrameRejected("wrong device or frame type")
        freshness = body[HEADER.size : HEADER.size + FRESHNESS.size]
        sequence, sent_ms = FRESHNESS.unpack(freshness)
        if sequence <= self._last_accepted:
            raise FrameRejected("replayed sequence number")
        if abs(now_ms - sent_ms) > max_age_ms:
            raise FrameRejected("timestamp outside the accepted window")
        self._last_accepted = sequence
        return self._crypt(freshness, body[HEADER.size + FRESHNESS.size :])


def overhead_percent(payload_bytes):
    """Authentication bytes relative to the payload, as plotted in Fig. 6."""
    return 100 * AUTH_OVERHEAD / payload_bytes
