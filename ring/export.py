"""Normalize ring readings into CONTRACT.md §1 samples and POST them to tiny's health ingest.

Sample: {ts ISO-UTC, metric, value, unit, source:"ring", raw?}
Device: {ble_address, name, kind:"sr116", firmware, hw:"HR3918"}
Auth: the Mac's fleet device credentials (~/.tiny/device.json: deviceId + token tind_…).
Fallback (offline / endpoint down): append to evidence/samples.jsonl in the same shape.
"""
from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

UNITS = dict(heart_rate="bpm", spo2="%", skin_temp="degC", steps="count", calories="kcal", distance="m",
             sleep_stage="stage", battery="%", wear="bool", charging="bool", button="event")
INGEST_URL = os.environ.get("TINY_HEALTH_INGEST", "https://tiny.technology/api/health/ingest")
FALLBACK = Path(os.environ.get("RING_SAMPLES_JSONL", "evidence/samples.jsonl"))
# JY sleepQuality → CONTRACT stage (0 awake 1 light 2 deep 3 rem 4 unknown). Provisional until proven live.
SLEEP_MAP = {0: 4, 1: 2, 2: 1, 3: 0, 4: 3}


def iso(ts: float | int) -> str:
    return datetime.fromtimestamp(ts, tz=timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def sample(metric: str, value: float, ts: float | None = None, raw: bytes | str | None = None, **extra) -> dict[str, Any]:
    s = dict(ts=iso(ts if ts is not None else time.time()), metric=metric, value=value, unit=UNITS[metric], source="ring")
    if raw is not None:
        s["raw"] = raw.hex() if isinstance(raw, (bytes, bytearray)) else raw
    s.update({k: v for k, v in extra.items() if v is not None})
    return s


# ---- converters from ring.codec.decode() dicts -----------------------------------------------
def from_hr(d: dict, raw: bytes | None = None) -> list[dict]:
    return [sample("heart_rate", d["heart_rate"], d.get("timestamp"), raw)] if d.get("heart_rate") else []


def from_spo2(d: dict, raw: bytes | None = None) -> list[dict]:
    return [sample("spo2", d["spo2"], d.get("timestamp"), raw)] if d.get("spo2") else []


def from_temperature(d: dict, raw: bytes | None = None) -> list[dict]:
    v = d.get("temperature_celsius")
    return [sample("skin_temp", round(v, 2), d.get("timestamp"), raw)] if v else []


def from_battery(d: dict, raw: bytes | None = None, ts: float | None = None) -> list[dict]:
    if "battery_percent" not in d:
        return []
    out = [sample("battery", d["battery_percent"], ts, raw)]
    if "charging" in d:
        out.append(sample("charging", int(bool(d["charging"])), ts, raw))
    return out


def from_button(d: dict, raw: bytes | None = None, ts: float | None = None) -> list[dict]:
    return [sample("button", d["event"], ts, raw)] if "event" in d else []


def from_step_history(items: Iterable[dict]) -> list[dict]:
    """cmd 33 items are per-bucket totals (duration, steps, calories, distance) → already deltas per bucket."""
    out = []
    for it in items:
        ts = it["timestamp"]
        for m, k in (("steps", "steps"), ("calories", "calories"), ("distance", "distance")):
            if it.get(k):
                out.append(sample(m, it[k], ts))
    return out


def from_health_record(items: Iterable[dict]) -> list[dict]:
    out = []
    for it in items:
        ts = it["timestamp"]
        if 25 <= it.get("heart_rate", 0) <= 250:
            out.append(sample("heart_rate", it["heart_rate"], ts))
        if 50 <= it.get("spo2", 0) <= 100:
            out.append(sample("spo2", it["spo2"], ts))
        t = it.get("temperature_tenths", 0)
        if t and -100 < t < 600:
            out.append(sample("skin_temp", t / 10, ts))
    return out


def from_sleep(items: Iterable[dict], session_id: str) -> list[dict]:
    """One row per stage-segment START (collapse consecutive equal stages)."""
    out, prev = [], None
    for it in items:
        st = SLEEP_MAP.get(it.get("sleepQuality"), 4)
        if st != prev:
            out.append(sample("sleep_stage", st, it["timestamp"], session_id=session_id,
                              raw=f"q{it.get('sleepQuality')}m{it.get('moveIntensity')}"))
            prev = st
    return out


# ---- transport -------------------------------------------------------------------------------
def _device_creds() -> tuple[str, str] | None:
    p = Path.home() / ".tiny" / "device.json"
    if not p.exists():
        return None
    d = json.loads(p.read_text())
    did, tok = d.get("deviceId") or d.get("device_id"), d.get("token") or d.get("device_token")
    return (did, tok) if did and tok else None


def post(samples: list[dict], device: dict[str, Any], *, url: str = INGEST_URL, timeout: float = 15) -> dict[str, Any]:
    """POST to ingest; on any failure append to FALLBACK jsonl and return {'ok': False, 'fallback': path}."""
    if not samples:
        return {"ok": True, "accepted": 0}
    creds = _device_creds()
    body = dict(device={"kind": "sr116", "hw": "HR3918", **device}, samples=samples)
    if creds:
        body.update(deviceId=creds[0], token=creds[1])
    try:
        req = urllib.request.Request(url, data=json.dumps(body).encode(), method="POST",
                                     headers={"content-type": "application/json", "user-agent": "tiny-ring-driver/0.1 (+lord-the-ring)"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            ct = resp.headers.get("content-type", "")
            text = resp.read().decode()
            if "json" not in ct:
                raise RuntimeError(f"ingest door returned {ct or 'no content-type'} (not live?)")
            return json.loads(text or "{}")
    except urllib.error.HTTPError as e:
        try:
            err = json.loads(e.read().decode())
        except Exception:  # noqa: BLE001
            err = {}
        if e.code in (400, 401, 403):  # our fault: do not queue garbage forever
            return {"ok": False, "status": e.code, **err}
        exc: Exception = e
        return _queue(samples, device, exc)
    except Exception as e:  # noqa: BLE001
        return _queue(samples, device, e)


def _queue(samples: list[dict], device: dict[str, Any], e: Exception) -> dict[str, Any]:
    if True:
        FALLBACK.parent.mkdir(parents=True, exist_ok=True)
        with FALLBACK.open("a") as f:
            for s in samples:
                f.write(json.dumps(dict(**s, device=device)) + "\n")
        return {"ok": False, "error": str(e), "fallback": str(FALLBACK), "queued": len(samples)}


def flush_fallback(device_default: dict[str, Any] | None = None) -> dict[str, Any]:
    """Re-post everything queued in FALLBACK (idempotent server-side)."""
    if not FALLBACK.exists():
        return {"ok": True, "accepted": 0}
    rows = [json.loads(l) for l in FALLBACK.read_text().splitlines() if l.strip()]
    if not rows:
        return {"ok": True, "accepted": 0}
    device = rows[0].get("device") or device_default or {}
    samples = [{k: v for k, v in r.items() if k != "device"} for r in rows]
    res = post(samples, device)
    if res.get("ok"):
        FALLBACK.unlink()
    return res


MEDIA_URL = os.environ.get("TINY_HEALTH_MEDIA", "https://tiny.technology/api/health/media")


def post_media(path: str, device: dict[str, Any], *, started_at: float | None = None, duration_s: float | None = None,
               url: str = MEDIA_URL, timeout: float = 60) -> dict[str, Any]:
    """POST one Ogg Opus voice memo to /api/health/media (lane H door, 16:40Z). 201 new · 200 duplicate (sha256) · 413 > 8 MB.
    started_at defaults to the file's RING_TS_MS Ogg comment, else its mtime."""
    import base64
    p = Path(path)
    data = p.read_bytes()
    if len(data) > 8 * 1024 * 1024:
        return {"ok": False, "status": 413, "error": f"{len(data)} bytes > 8 MB door limit — split the memo first"}
    if started_at is None:
        started_at = _ring_ts_from_ogg(data) or p.stat().st_mtime
    if duration_s is None:
        duration_s = _ogg_duration_s(data)
    creds = _device_creds()
    body: dict[str, Any] = dict(device={"kind": "sr116", "hw": "HR3918", **device}, kind="audio_note", started_at=iso(started_at),
                                mime="audio/ogg", data_base64=base64.b64encode(data).decode())
    if duration_s:
        body["duration_s"] = round(duration_s, 1)
    if creds:
        body.update(deviceId=creds[0], token=creds[1])
    try:
        req = urllib.request.Request(url, data=json.dumps(body).encode(), method="POST",
                                     headers={"content-type": "application/json", "user-agent": "tiny-ring-driver/0.1 (+lord-the-ring)"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return {"http": resp.status, **json.loads(resp.read().decode() or "{}")}
    except urllib.error.HTTPError as e:
        try:
            err = json.loads(e.read().decode())
        except Exception:  # noqa: BLE001
            err = {}
        return {"ok": False, "status": e.code, **err}
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "error": str(e)}


def _ring_ts_from_ogg(data: bytes) -> float | None:
    i = data.find(b"RING_TS_MS=")
    if i < 0:
        return None
    j = i + len(b"RING_TS_MS=")
    k = j
    while k < len(data) and data[k:k + 1].isdigit():
        k += 1
    try:
        ms = int(data[j:k])
    except ValueError:
        return None
    return ms / 1000.0 if ms > 10_000_000_000 else float(ms)  # ring stamps ms since epoch; tolerate seconds


def _ogg_duration_s(data: bytes) -> float | None:
    """Last Ogg page granule position / 48000 (Opus granules are always 48 kHz), minus pre-skip."""
    import struct as _s
    last = data.rfind(b"OggS")
    if last < 0 or last + 14 > len(data):
        return None
    granule = _s.unpack_from("<q", data, last + 6)[0]
    head = data.find(b"OpusHead")
    pre_skip = _s.unpack_from("<H", data, head + 10)[0] if head >= 0 else 0
    return max(granule - pre_skip, 0) / 48000.0
