"""ring bridge — keep a ring connected, mirror LoraFit's session, and stream everything into tiny health.

Loop:  scan → connect → handshake (time/app-info/auto-HR/features/info/battery) → history sync (steps/sleep/records
       for `days`) → live listen (cmd 11 HR, cmd 6 battery, cmd 24 SpO2, cmd 21 temp, cmd 40 button, cmd 29 steps)
       → flush a batch to POST /api/health/ingest every `flush_s` (or when 50 samples pile up) → on disconnect, back
       off and reconnect.  Every frame is also written to the evidence JSONL.
"""
from __future__ import annotations

import asyncio
import json
import sys
import time
from typing import Any

from . import codec, commands as C, export as X
from .codec import Cmd
from .transport import Ring, find_ring, Evidence


def _log(msg: str) -> None:
    print(time.strftime("%H:%M:%S"), msg, file=sys.stderr, flush=True)


class Bridge:
    def __init__(self, address: str | None, evidence: str, days: int = 2, flush_s: float = 30.0, resync_s: float = 900.0,
                 post: bool = True, auto_hr_min: int = 5):
        self.address, self.evidence, self.days = address, evidence, days
        self.flush_s, self.resync_s, self.post, self.auto_hr_min = flush_s, resync_s, post, auto_hr_min
        self.pending: list[dict] = []
        self.device: dict[str, Any] = {"kind": "sr116", "hw": "HR3918"}
        self.stats = dict(posted=0, rejected=0, frames=0, reconnects=0, last_hr=None, battery=None, charging=False)
        self._last_batt_key: tuple | None = None
        self._last_batt_post = 0.0
        self.step_prev: dict | None = None
        self._stop = asyncio.Event()

    # ---- frame → samples --------------------------------------------------------------------------------
    def _tag_charging(self, start: int) -> None:
        """Vitals measured while the ring sits in the cradle are optical artefacts (HR 80-103, SpO2 97-99, 31 °C seen
        on the charger). Keep them but tag raw with ' charging' so the platform can down-weight/hide them."""
        if not self.stats.get("charging"):
            return
        for s in self.pending[start:]:
            if s["metric"] in ("heart_rate", "spo2", "skin_temp", "hrv"):
                s["raw"] = ((s.get("raw") or "")[:110] + " charging").strip()

    def on_frame(self, fr: codec.Frame, d: dict) -> None:
        self.stats["frames"] += 1
        now = time.time()
        cmd = fr.cmd
        start = len(self.pending)
        self._on_frame(fr, d, now, cmd)
        self._tag_charging(start)

    def _on_frame(self, fr: codec.Frame, d: dict, now: float, cmd: int) -> None:
        if cmd == Cmd.HR_DATA:
            s = X.from_hr(d, fr.payload)
            if s:
                self.stats["last_hr"] = d["heart_rate"]
            self.pending += s
        elif cmd == Cmd.GET_BATTERY:
            self.stats["battery"] = d.get("battery_percent")
            self.stats["charging"] = bool(d.get("charging"))
            # Battery ticks arrive every ~30 s while charging; post one per 5 min unless the level or state changes.
            key = (d.get("battery_percent"), bool(d.get("charging")))
            if key != self._last_batt_key or now - self._last_batt_post >= 300:
                self.pending += X.from_battery(d, fr.payload, now)
                self._last_batt_key, self._last_batt_post = key, now
        elif cmd == Cmd.SPO2_DATA:
            self.pending += X.from_spo2(d, fr.payload)
        elif cmd == Cmd.TEMPERATURE_DATA:
            self.pending += X.from_temperature(d, fr.payload)
        elif cmd == Cmd.BUTTON_EVENT:
            self.pending += X.from_button(d, fr.payload, now)
        elif cmd == Cmd.GET_STEP_INFO and "steps" in d:  # day-cumulative snapshot → delta vs previous snapshot
            if self.step_prev and d["steps"] >= self.step_prev["steps"] and d["timestamp"] >= self.step_prev["timestamp"]:
                for m in ("steps", "calories", "distance"):
                    dv = d.get(m, 0) - self.step_prev.get(m, 0)
                    if dv > 0:
                        self.pending.append(X.sample(m, dv, d["timestamp"], fr.payload))
            self.step_prev = d
        elif cmd == Cmd.GET_DEVICE_INFO and "mac_address" in d:
            self.device.update(ble_address=d["mac_address"], firmware=str(d.get("firmware_version", "")))
        elif cmd == 68 and "name" in d:
            self.device["name"] = d["name"]

    # ---- voice memos -------------------------------------------------------------------------------------
    MEMO_DIR = "~/.tiny/ring/private/memos"

    async def sync_memos(self, r: Ring) -> None:
        """If the ring holds recorded memos: pull them (0x40 → 0x34 stream) into MEMO_DIR, POST to /api/health/media,
        and let the ring delete its copy (the file on disk is the durable copy; unposted files are retried next sync)."""
        from pathlib import Path
        from . import audio
        d = Path(self.MEMO_DIR).expanduser()
        d.mkdir(parents=True, exist_ok=True)
        try:
            st = await audio.query_state(r)
            if st.get("offline_recording") or st.get("online_recording") or st.get("ai_dialog"):
                _log(f"memo sync skipped: recording in progress (audio_state=0x{st.get('state', 0):02x})")
                return
            n = await audio.file_count(r)
        except Exception as e:  # noqa: BLE001
            _log(f"memo count failed: {e}")
            return
        if n:
            out = d / f"memo-{time.strftime('%Y%m%dT%H%M%SZ', time.gmtime())}.opus"
            res = await audio.pull_offline(r, str(out), clear=True)
            _log(f"memo pulled: files={n} frames={res.get('frames')} bytes={res.get('opus_bytes')} → {out.name}"
                 f" (ring now {res.get('file_count_after_clear')})")
            self.stats["memos"] = self.stats.get("memos", 0) + (1 if res.get("opus_bytes") else 0)
        for f in sorted(d.glob("memo-*.opus")):  # post everything not yet posted (idempotent server-side by sha256)
            if f.with_suffix(".posted.json").exists() or not self.post:
                continue
            res = await asyncio.to_thread(X.post_media, str(f), self.device)
            if res.get("ok"):
                f.with_suffix(".posted.json").write_text(json.dumps(res))
                _log(f"memo posted: {f.name} → {res.get('id')} dup={res.get('duplicate')} inbox={res.get('inbox_id')}")
            else:
                _log(f"memo post failed ({res.get('status') or res.get('error')}): {f.name} — kept for retry")

    # ---- history -----------------------------------------------------------------------------------------
    async def sync_history(self, r: Ring) -> None:
        for day in range(self.days):
            st = await C.get_step_history(r, day)
            self.pending += X.from_step_history(st["items"])
            sl = await C.get_sleep(r, day)
            night = time.strftime("%Y-%m-%d", time.localtime((sl["day_start_utc"] or time.time()) - 86400 * day))
            if self.stats.get("charging") and day == 0:
                _log("sleep day-0 skipped: ring is charging (cradle 'sleep' would become tonight's night)")
            else:
                self.pending += X.from_sleep(sl["items"], f"sl_{self.device.get('ble_address', 'x').replace(':', '').lower()}_{night}")
            hr = await C.get_health_record(r, day)
            start = len(self.pending)
            self.pending += X.from_health_record(hr["items"])
            self._tag_charging(start)
            _log(f"history day-{day}: steps={len(st['items'])} sleep={len(sl['items'])} records={len(hr['items'])}")
        await self.flush()

    # ---- posting -----------------------------------------------------------------------------------------
    async def flush(self) -> None:
        if not self.pending:
            return
        batch, self.pending = self.pending, []
        if not self.post:
            _log(f"(dry) {len(batch)} samples: " + ", ".join(sorted({s['metric'] for s in batch})))
            return
        res = await asyncio.to_thread(X.post, batch, self.device)
        if res.get("ok"):
            self.stats["posted"] += res.get("accepted", 0)
            self.stats["rejected"] += len(res.get("rejected") or [])
            _log(f"posted {res.get('accepted')} (rejected {len(res.get('rejected') or [])}) battery={res.get('battery')}")
            if res.get("rejected"):
                _log("rejected: " + json.dumps(res["rejected"][:3]))
        else:
            _log(f"post failed: {json.dumps(res)[:200]}")

    # ---- main loop ----------------------------------------------------------------------------------------
    async def session(self) -> None:
        address = self.address
        if not address:
            hit = await find_ring(15)
            if not hit:
                raise RuntimeError("no ring advertising")
            dev, adv = hit
            address = dev.address
            _log(f"found {adv.local_name} {address} rssi={adv.rssi}")
        ring = Ring(address, Evidence(self.evidence))
        async with ring as r:
            r.listeners.append(self.on_frame)
            hs = await C.handshake(r, auto_hr=True, interval_min=self.auto_hr_min, heartbeat=True)
            _log(f"handshake ok: {self.device.get('name')} fw={self.device.get('firmware')} battery={self.stats['battery']}")
            await self.sync_history(r)
            await self.sync_memos(r)
            await r.send(Cmd.OPEN_HR, reply=-1)  # live HR while worn (LoraFit does this when the HR screen is open)
            last_flush = last_sync = time.monotonic()
            while r.client and r.client.is_connected and not self._stop.is_set():
                await asyncio.sleep(1.0)
                if self.paused():
                    await self.flush()
                    _log("pause file present → releasing the ring (rm ~/.tiny/ring/pause to resume)")
                    return
                if len(self.pending) >= 50 or time.monotonic() - last_flush >= self.flush_s:
                    await self.flush()
                    last_flush = time.monotonic()
                if time.monotonic() - last_sync >= self.resync_s:
                    await C.get_steps(r)
                    await C.get_battery(r)
                    await self.sync_history(r)
                    await self.sync_memos(r)
                    last_sync = time.monotonic()
            await self.flush()

    PAUSE_FILE = "~/.tiny/ring/pause"

    def paused(self) -> bool:
        """Another agent wants the ring: `touch ~/.tiny/ring/pause` → bridge disconnects within ~1 s and waits; `rm` → reconnects."""
        from pathlib import Path
        return Path(self.PAUSE_FILE).expanduser().exists()

    async def run(self) -> None:
        backoff = 5.0
        while not self._stop.is_set():
            if self.paused():
                await asyncio.sleep(2.0)
                continue
            try:
                await self.session()
                backoff = 5.0
                _log("disconnected; reconnecting")
            except Exception as e:  # noqa: BLE001
                _log(f"session error: {type(e).__name__}: {e} — retry in {backoff:.0f}s")
                await asyncio.sleep(backoff)
                backoff = min(backoff * 2, 120.0)
            self.stats["reconnects"] += 1

    def stop(self) -> None:
        self._stop.set()
