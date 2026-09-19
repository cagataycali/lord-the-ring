"""Voice-memo path: Opus frames from the ring → .opus (Ogg) file → wav via ffmpeg.

Wire facts (PROTOCOL §5, credit lane S): the ring records Opus 16 kHz mono, 20 ms frames, FIXED 40 B/frame (16 kbps
CBR) and stores raw frames on flash — no container.  Frame payload for cmds 0x32/0x33 (online) and 0x34 (offline):
    0   4   u32 LE ring-clock seconds (local-epoch, = recording START for packet 1, then +1 PER PACKET — a sequence
            number seeded with the start time, NOT the packet's real time; 12 frames = 240 ms of audio per packet)
    4   2   u16 zero (observed 0000 on all 1522 packets)
    6   k*40  Opus frames (TOC 0xB8 = CELT FB 20 ms mono; 486-B packets → k = 12)
Offline flow (hr7.getOfflineAudioData): 0x40 stopOfflineRecordTransfer · 1 s · 0x34 getOfflineAudioData → stream of
0x34 packets (header index 1..total) · 0x36 clearOfflineAudioData(remaining) → u16 remaining; repeat while > 0.
Online flow: 0x30 controlAudioMode(1) → 0x32/0x33 frames → 0x30 controlAudioMode(0).
"""
from __future__ import annotations

import asyncio
import shutil
import struct
import subprocess
import time
import zlib
from dataclasses import dataclass, field
from typing import Any

from .codec import Cmd, Frame
from .transport import Ring

FRAME_BYTES = 40
FRAME_MS = 20
SAMPLE_RATE = 16000
GRANULE_PER_FRAME = 960  # Ogg Opus granule is always in 48 kHz units: 20 ms = 960

CMD_ONLINE_A, CMD_ONLINE_B, CMD_OFFLINE = 0x32, 0x33, 0x34
CMD_CLEAR_OFFLINE, CMD_STOP_TRANSFER, CMD_STOP_RECORD = 0x36, 0x40, 0x3F
AUDIO_CMDS = {CMD_ONLINE_A, CMD_ONLINE_B, CMD_OFFLINE}


@dataclass
class AudioPacket:
    cmd: int
    ts_ms: int
    frames: list[bytes]
    index: int = 1
    total: int = 1
    remainder: bytes = b""


def parse_audio_payload(fr: Frame) -> AudioPacket:
    p = fr.payload
    ts = int.from_bytes(p[:4], "little") if len(p) >= 6 else 0  # see module doc: seconds seed + per-packet counter
    body = p[6:]
    k = len(body) // FRAME_BYTES
    frames = [bytes(body[i * FRAME_BYTES:(i + 1) * FRAME_BYTES]) for i in range(k)]
    return AudioPacket(fr.cmd, ts, frames, fr.idx, fr.total, bytes(body[k * FRAME_BYTES:]))


def audio_state_bits(state: int) -> dict[str, Any]:
    return {
        "state": state,
        "online_recording": bool(state & 0x03),
        "ai_dialog": bool(state & 0x0C),
        "offline_recording": bool(state & 0x30) and not (state & 0x40),
        "offline_done_sync_pending": state == 0x50,
    }


# ---- Ogg Opus muxer (pure python; RFC 7845) -----------------------------------------------------------------
_CRC_TABLE = []
for _i in range(256):
    _r = _i << 24
    for _ in range(8):
        _r = ((_r << 1) ^ 0x04C11DB7) if _r & 0x80000000 else (_r << 1)
    _CRC_TABLE.append(_r & 0xFFFFFFFF)


def _ogg_crc(data: bytes) -> int:
    crc = 0
    for b in data:
        crc = ((crc << 8) & 0xFFFFFFFF) ^ _CRC_TABLE[((crc >> 24) & 0xFF) ^ b]
    return crc


def _page(serial: int, seq: int, granule: int, packets: list[bytes], flags: int = 0) -> bytes:
    segs = bytearray()
    for pk in packets:
        n = len(pk)
        while n >= 255:
            segs.append(255)
            n -= 255
        segs.append(n)
    hdr = struct.pack("<4sBBqIIIB", b"OggS", 0, flags, granule, serial, seq, 0, len(segs)) + bytes(segs)
    body = b"".join(packets)
    crc = _ogg_crc(hdr + body)
    return hdr[:22] + struct.pack("<I", crc) + hdr[26:] + body


def opus_head(channels: int = 1, pre_skip: int = 0, rate: int = SAMPLE_RATE) -> bytes:
    return b"OpusHead" + struct.pack("<BBHIhB", 1, channels, pre_skip, rate, 0, 0)


def opus_tags(vendor: str = "lord-the-ring", comments: dict[str, str] | None = None) -> bytes:
    cs = [f"{k}={v}".encode() for k, v in (comments or {}).items()]
    out = b"OpusTags" + struct.pack("<I", len(vendor)) + vendor.encode() + struct.pack("<I", len(cs))
    for c in cs:
        out += struct.pack("<I", len(c)) + c
    return out


def write_ogg_opus(path: str, frames: list[bytes], comments: dict[str, str] | None = None, frames_per_page: int = 50) -> int:
    """Wrap raw 20 ms Opus frames into an .opus file. Returns byte count written."""
    serial = zlib.crc32(path.encode()) & 0xFFFFFFFF
    out = bytearray()
    out += _page(serial, 0, 0, [opus_head()], flags=0x02)
    out += _page(serial, 1, 0, [opus_tags(comments=comments)])
    seq, granule = 2, 0
    for i in range(0, len(frames), frames_per_page):
        chunk = frames[i:i + frames_per_page]
        granule += GRANULE_PER_FRAME * len(chunk)
        last = i + frames_per_page >= len(frames)
        out += _page(serial, seq, granule, chunk, flags=0x04 if last else 0)
        seq += 1
    if not frames:  # still a valid (empty) stream
        out += _page(serial, seq, 0, [], flags=0x04)
    with open(path, "wb") as f:
        f.write(out)
    return len(out)


def to_wav(opus_path: str, wav_path: str | None = None) -> str | None:
    ff = shutil.which("ffmpeg")
    if not ff:
        return None
    wav_path = wav_path or opus_path.rsplit(".", 1)[0] + ".wav"
    subprocess.run([ff, "-y", "-loglevel", "error", "-i", opus_path, "-ar", str(SAMPLE_RATE), "-ac", "1", wav_path], check=True)
    return wav_path


# ---- live flows -------------------------------------------------------------------------------------------------
@dataclass
class Collector:
    frames: list[bytes] = field(default_factory=list)
    packets: int = 0
    first_ts: int | None = None
    last_ts: int | None = None
    last_index: int = 0
    total: int = 0
    remainder_bytes: int = 0
    done: asyncio.Event = field(default_factory=asyncio.Event)
    last_rx: float = 0.0

    ring_remaining: int | None = None

    def __call__(self, fr: Frame, _d: dict) -> None:
        if fr.cmd == CMD_CLEAR_OFFLINE and len(fr.payload) >= 2:
            self.ring_remaining = struct.unpack_from("<H", fr.payload)[0]
            return
        if fr.cmd not in AUDIO_CMDS:
            return
        pk = parse_audio_payload(fr)
        self.packets += 1
        self.frames += pk.frames
        self.remainder_bytes += len(pk.remainder)
        self.first_ts = pk.ts_ms if self.first_ts is None else self.first_ts
        self.last_ts, self.last_index, self.total = pk.ts_ms, pk.index, pk.total
        self.last_rx = time.monotonic()
        if fr.cmd == CMD_OFFLINE and pk.total and pk.index >= pk.total:
            self.done.set()

    def summary(self) -> dict[str, Any]:
        return dict(packets=self.packets, frames=len(self.frames), seconds=len(self.frames) * FRAME_MS / 1000,
                    first_ts_ms=self.first_ts, last_ts_ms=self.last_ts, progress=f"{self.last_index}/{self.total}",
                    remainder_bytes=self.remainder_bytes)


async def query_state(r: Ring) -> dict[str, Any]:
    res = await r.send(Cmd.QUERY_AUDIO_STATE, reply=Cmd.QUERY_AUDIO_STATE)
    if res is None:
        return {"error": "no reply"}
    fr = res[0]
    st = fr.payload[0] if fr.payload else 0
    return {**audio_state_bits(st), "ext": fr.payload[1] if len(fr.payload) > 1 else None, "hex": fr.payload.hex()}


async def file_count(r: Ring) -> int | None:
    res = await r.send(Cmd.QUERY_OFFLINE_FILE_COUNT, reply=Cmd.QUERY_OFFLINE_FILE_COUNT)
    return struct.unpack_from("<H", res[0].payload)[0] if res is not None and len(res[0].payload) >= 2 else None


async def pull_offline(r: Ring, out_path: str, idle_s: float = 3.0, max_s: float = 300.0, clear: bool = True) -> dict[str, Any]:
    """Download the recorded-on-ring memo(s) into one .opus file. Mirrors hr7.getOfflineAudioData()."""
    count = await file_count(r)
    col = Collector()
    r.listeners.append(col)
    try:
        await r.send(CMD_STOP_TRANSFER, reply=-1)
        await asyncio.sleep(1.0)
        await r.send(CMD_OFFLINE, reply=-1)
        t0 = time.monotonic()
        col.last_rx = t0
        while not col.done.is_set() and time.monotonic() - t0 < max_s:
            await asyncio.sleep(0.2)
            if col.packets and time.monotonic() - col.last_rx > idle_s:
                break
            if not col.packets and time.monotonic() - t0 > idle_s * 2:
                break  # onOfflineAudioEmpty
    finally:
        r.listeners.remove(col)
    remaining = None
    if clear and col.frames:
        # LIVE 2026-09-19: right after the last 0x34 packet the RING pushes `0x36 <u16 remaining>` (onOfflineAudioUploadCompleted);
        # the app echoes `0x36 <same remaining>` and the ring deletes the file (file count → 0). Echo what the ring said.
        ring_rem = col.ring_remaining
        if ring_rem is None:  # did not see it yet — give it a moment
            for _ in range(20):
                await asyncio.sleep(0.1)
                if col.ring_remaining is not None:
                    ring_rem = col.ring_remaining
                    break
        ack = struct.pack("<H", ring_rem if ring_rem is not None else max((count or 1) - 1, 0))
        await r.send(CMD_CLEAR_OFFLINE, ack, reply=-1)
        await asyncio.sleep(0.5)
        remaining = await file_count(r)
    res: dict[str, Any] = {"file_count_before": count, **col.summary(), "ring_reported_remaining": col.ring_remaining,
                           "file_count_after_clear": remaining}
    if col.frames:
        res["opus_path"] = out_path
        res["opus_bytes"] = write_ogg_opus(out_path, col.frames, {"TITLE": "ring memo", "ENCODER": "lord-the-ring pull_offline",
                                                                    "RING_TS_MS": str(col.first_ts)})
        res["wav_path"] = to_wav(out_path)
    return res


async def record_online(r: Ring, seconds: float, out_path: str, mode: int = 1) -> dict[str, Any]:
    """Phone-driven live recording: controlAudioMode(mode) → 0x32/0x33 frames → controlAudioMode(0)."""
    col = Collector()
    r.listeners.append(col)
    try:
        ack = await r.send(Cmd.CONTROL_AUDIO_MODE, bytes([mode]), reply=Cmd.CONTROL_AUDIO_MODE)
        state0 = await query_state(r)
        await asyncio.sleep(seconds)
        state1 = await query_state(r)
        stop = await r.send(Cmd.CONTROL_AUDIO_MODE, b"\x00", reply=Cmd.CONTROL_AUDIO_MODE)
    finally:
        r.listeners.remove(col)
    res: dict[str, Any] = {"start_ack": ack[0].payload.hex() if ack else None, "state_after_start": state0,
                           "state_before_stop": state1, "stop_ack": stop[0].payload.hex() if stop else None, **col.summary()}
    if col.frames:
        res["opus_path"] = out_path
        res["opus_bytes"] = write_ogg_opus(out_path, col.frames, {"TITLE": "ring live", "ENCODER": "lord-the-ring record_online"})
        res["wav_path"] = to_wav(out_path)
    return res
