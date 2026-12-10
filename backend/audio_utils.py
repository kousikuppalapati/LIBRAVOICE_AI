"""Audio conversion and chunk-alignment utilities for LibraVoice.

Provides pure-Python 16-bit signed little-endian mono PCM resampling,
base64 encoding/decoding, and Exotel-compatible 320-byte-aligned outbound
buffering.
"""

import base64
import binascii
from array import array
import sys

EXOTEL_CHUNK_ALIGNMENT = 320
EXOTEL_DEFAULT_CHUNK_BYTES = 3200  # 10 * 320 bytes (~200 ms at 8 kHz)
EXOTEL_MAX_CHUNK_BYTES = 100 * 1024  # 100 KB documented max


def _bytes_to_int16_array(pcm_bytes: bytes) -> array:
    """Decode little-endian 16-bit signed PCM bytes into an array('h')."""
    even_len = len(pcm_bytes) - (len(pcm_bytes) % 2)
    samples = array("h")
    samples.frombytes(pcm_bytes[:even_len])
    if sys.byteorder != "little":
        samples.byteswap()
    return samples


def _int16_array_to_bytes(samples: array) -> bytes:
    """Encode an array('h') into little-endian 16-bit signed PCM bytes."""
    if sys.byteorder != "little":
        out = array("h", samples)
        out.byteswap()
        return out.tobytes()
    return samples.tobytes()


def resample_pcm16(pcm_bytes: bytes, src_rate: int, dst_rate: int) -> bytes:
    """Resample 16-bit signed little-endian mono PCM between sample rates.

    Uses linear interpolation so any negotiated Exotel rate (e.g., 8000, 16000,
    or 24000 Hz) converts cleanly to/from Gemini Live's 16000 Hz input and
    24000 Hz output rates without deprecated stdlib dependencies.
    """
    if src_rate <= 0 or dst_rate <= 0:
        raise ValueError("Sample rates must be positive integers.")
    if not pcm_bytes or len(pcm_bytes) < 2:
        return b""
    if src_rate == dst_rate:
        even_len = len(pcm_bytes) - (len(pcm_bytes) % 2)
        return pcm_bytes[:even_len]

    in_samples = _bytes_to_int16_array(pcm_bytes)
    in_len = len(in_samples)
    if in_len == 0:
        return b""

    out_len = max(1, int(round(in_len * dst_rate / src_rate)))
    ratio = src_rate / dst_rate
    out_samples = array("h", [0]) * out_len

    for i in range(out_len):
        src_pos = i * ratio
        low = int(src_pos)
        if low >= in_len - 1:
            sample = in_samples[in_len - 1]
        else:
            frac = src_pos - low
            sample = int(round(in_samples[low] * (1.0 - frac) + in_samples[low + 1] * frac))
        if sample > 32767:
            sample = 32767
        elif sample < -32768:
            sample = -32768
        out_samples[i] = sample

    return _int16_array_to_bytes(out_samples)


def decode_base64_audio(payload: str) -> bytes | None:
    """Decode a base64 audio payload, returning None if malformed."""
    if not payload or not isinstance(payload, str):
        return None
    try:
        return base64.b64decode(payload, validate=True)
    except (binascii.Error, ValueError):
        return None


def encode_base64_audio(pcm_bytes: bytes) -> str:
    """Encode raw PCM bytes to an ASCII base64 string."""
    return base64.b64encode(pcm_bytes).decode("ascii")


class PcmChunkBuffer:
    """Buffers outbound PCM audio into Exotel-compliant 320-byte-aligned chunks."""

    def __init__(
        self,
        chunk_bytes: int = EXOTEL_DEFAULT_CHUNK_BYTES,
        alignment: int = EXOTEL_CHUNK_ALIGNMENT,
    ) -> None:
        if alignment <= 0:
            raise ValueError("alignment must be positive.")
        if chunk_bytes < alignment or chunk_bytes % alignment != 0:
            raise ValueError("chunk_bytes must be a positive multiple of alignment.")
        if chunk_bytes > EXOTEL_MAX_CHUNK_BYTES:
            raise ValueError("chunk_bytes exceeds Exotel 100 KB limit.")

        self._chunk_bytes = chunk_bytes
        self._alignment = alignment
        self._buffer = bytearray()

    def push(self, pcm_bytes: bytes) -> list[bytes]:
        """Append PCM bytes and return any full aligned chunks ready to send."""
        if not pcm_bytes:
            return []
        self._buffer.extend(pcm_bytes)
        ready: list[bytes] = []
        while len(self._buffer) >= self._chunk_bytes:
            ready.append(bytes(self._buffer[: self._chunk_bytes]))
            del self._buffer[: self._chunk_bytes]
        return ready

    def flush(self) -> bytes | None:
        """Flush remaining buffered bytes, zero-padding to the next 320-byte multiple."""
        if not self._buffer:
            return None
        remainder = len(self._buffer) % self._alignment
        if remainder != 0:
            self._buffer.extend(b"\x00" * (self._alignment - remainder))
        chunk = bytes(self._buffer)
        self._buffer.clear()
        return chunk

    def clear(self) -> None:
        """Discard all buffered unsent audio (used on barge-in interruption)."""
        self._buffer.clear()

    def __len__(self) -> int:
        return len(self._buffer)

class StreamResampler:
    """Integrate sample intervals on an integer clock; preserve phase across packets."""
    def __init__(self, source_rate: int, target_rate: int):
        if min(source_rate,target_rate) <= 0:
            raise ValueError("Sample rates must be positive")
        self.source_rate = source_rate
        self.target_rate = target_rate
        self.remaining = source_rate
        self.weighted = 0
        self.trailing = b""

    def convert(self, data: bytes) -> bytes:
        data = self.trailing + data
        paired = len(data) - len(data)%2
        self.trailing = data[paired:]
        if self.source_rate == self.target_rate:
            return data[:paired]
        out = array("h")
        for sample in _bytes_to_int16_array(data[:paired]):
            ticks = self.target_rate
            while ticks:
                width = min(self.remaining,ticks)
                self.weighted += width*sample
                self.remaining -= width
                ticks -= width
                if not self.remaining:
                    out.append(round(self.weighted/self.source_rate))
                    self.remaining = self.source_rate
                    self.weighted = 0
        return _int16_array_to_bytes(out)
