"""SY15-B (RWfit / RW SDK v2) driver: bleak transport + command helpers + the `ring-cli sy15 …` sub-app.

Every raw write/notify and every decoded frame is appended to an evidence JSONL (default evidence/sy15.jsonl).
The JY paths (transport.py / commands.py / codec.py) are untouched — this is a sibling family.

macOS keeps these rings connected as a bonded HID "Mouse" (same quirk as the JY ring, PROTOCOL §7d): we attach to the
already-connected peripheral when there is one, so the owner's phone app never has to be disconnected.
"""
from __future__ import annotations

import asyncio
import json
import sys
import time
from pathlib import Path
from typing import Any, Callable

import typer
from bleak import BleakClient, BleakScanner
from bleak.backends.device import BLEDevice

from . import sy15_codec as C

SVC = "0000a00a-0000-1000-8000-00805f9b34fb"
CH_WRITE = "0000b002-0000-1000-8000-00805f9b34fb"
CH_NOTIFY = "0000b003-0000-1000-8000-00805f9b34fb"
CID_RW = 0x06D6          # Shenzhen Ruiwo; SDK scan filter is the mfg prefix d6 06 02 00
NAME_PREFIXES = ("SY15",)


def is_sy15(name: str | None, uuids: list[str], mfr: dict[int, bytes]) -> bool:
    n = (name or "").upper()
    return n.startswith(NAME_PREFIXES) or CID_RW in mfr or any("a00a" in u.lower() for u in uuids)


def decode_mfr(mfr: dict[int, bytes]) -> dict[str, Any] | None:
    """d606 | 02 00 | 81 00 | 52 46 | 00 00 00 9e a6 80 | 'CD30460003' — pidType 2 marker, then ASCII serial tail.
    Only the company id + `0200` marker are vendor-documented (SDK scan filter); the rest is observed, not decoded."""
    raw = mfr.get(CID_RW)
    if raw is None:
        return None
    tail = raw[12:]
    ascii_tail = tail.decode("ascii", "replace") if tail and all(32 <= b < 127 for b in tail) else None
    return dict(cid="06D6", marker=raw[:2].hex(), body=raw[2:12].hex(), serial=ascii_tail, raw=raw.hex())


class Evidence:
    def __init__(self, path: str):
        self.p = Path(path)
        self.p.parent.mkdir(parents=True, exist_ok=True)

    def log(self, **kw):
        kw.setdefault("ts", time.time())
        with self.p.open("a") as f:
            f.write(json.dumps(kw, default=str) + "\n")


async def system_connected(address: str | None = None) -> list[BLEDevice]:
    if sys.platform != "darwin":
        return []
    try:
        from bleak.backends.corebluetooth.CentralManagerDelegate import CentralManagerDelegate
        from CoreBluetooth import CBUUID
    except Exception:  # noqa: BLE001
        return []
    cmd = CentralManagerDelegate()
    await cmd.wait_until_ready()
    out = []
    for p in cmd.central_manager.retrieveConnectedPeripheralsWithServices_([CBUUID.UUIDWithString_("A00A")]):
        ident = str(p.identifier().UUIDString())
        if address and ident.upper() != address.upper():
            continue
        out.append(BLEDevice(ident, p.name(), (p, cmd)))
    return out


async def scan(seconds: float = 15.0, address: str | None = None):
    found = asyncio.get_event_loop().create_future()

    def cb(dev, adv):
        if found.done():
            return
        if (address and dev.address.upper() == address.upper()) or (
            not address and is_sy15(adv.local_name, adv.service_uuids, adv.manufacturer_data)
        ):
            found.set_result((dev, adv))

    sc = BleakScanner(cb)
    await sc.start()
    try:
        return await asyncio.wait_for(found, timeout=seconds)
    except asyncio.TimeoutError:
        return None
    finally:
        await sc.stop()


class SY15Ring:
    """One connected RWfit ring. `async with SY15Ring.attach(...) as r:`"""

    def __init__(self, dev: BLEDevice, ev: Evidence, verbose: bool = True):
        self.dev = dev
        self.ev = ev
        self.verbose = verbose
        self.client = BleakClient(dev, timeout=20)
        self.rx = C.Reassembler()
        self.frames: asyncio.Queue[C.Frame] = asyncio.Queue()
        self.listeners: list[Callable[[C.Frame], None]] = []
        self.initialized = False
        self.menu: bytes | None = None

    @classmethod
    async def attach(cls, address: str | None, evidence: str, verbose: bool = True, scan_s: float = 15.0) -> "SY15Ring":
        ev = Evidence(evidence)
        held = await system_connected(address)
        if held:
            dev = held[0]
            if verbose:
                typer.echo(f"attaching to macOS-held {dev.name} {dev.address}", err=True)
            ev.log(kind="attach", address=dev.address, name=dev.name, via="system-connected")
        else:
            hit = await scan(scan_s, address)
            if not hit:
                typer.echo("no SY15 ring advertising and none held by macOS (connected to the phone's RWfit app?)", err=True)
                raise typer.Exit(2)
            dev, adv = hit
            if verbose:
                typer.echo(f"found {adv.local_name} {dev.address} rssi={adv.rssi}", err=True)
            ev.log(kind="adv", address=dev.address, name=adv.local_name, rssi=adv.rssi, uuids=adv.service_uuids,
                   mfr={f"{k:04x}": v.hex() for k, v in adv.manufacturer_data.items()})
        return cls(dev, ev, verbose)

    async def __aenter__(self):
        await self.client.__aenter__()
        self.ev.log(kind="connect", address=self.dev.address, mtu=self.client.mtu_size)
        await self.client.start_notify(CH_NOTIFY, self._on_notify)
        await asyncio.sleep(0.2)
        return self

    async def __aexit__(self, *a):
        try:
            await self.client.stop_notify(CH_NOTIFY)
        except Exception:  # noqa: BLE001
            pass
        await self.client.__aexit__(*a)

    # ── transport ──────────────────────────────────────────────────────────────
    def _on_notify(self, _h, data: bytearray):
        self.ev.log(dir="rx", raw=bytes(data).hex())
        for f in self.rx.push(bytes(data)):
            self.ev.log(dir="rx-frame", flag=f.flag, key=f"{f.key:04x}", kf=f.key_flag, data=f.data.hex())
            if self.verbose:
                typer.echo(f"  <- {f}", err=True)
            if f.flag == C.FLAG_REQ:  # device-initiated request → empty 0x11 echo (SDK queue.handleFrame)
                asyncio.ensure_future(self._write(C.ack_for(f), note="ack"))
            for cb in list(self.listeners):
                try:
                    cb(f)
                except Exception:  # noqa: BLE001
                    pass
            self.frames.put_nowait(f)

    async def _write(self, raw: bytes, note: str = ""):
        self.ev.log(dir="tx", raw=raw.hex(), note=note)
        await self.client.write_gatt_char(CH_WRITE, raw, response=False)

    async def cmd(self, raw: bytes, key: int, timeout: float = 5.0, note: str = "", retries: int = 2) -> C.Frame | None:
        """Write a 0x01 request; return the first non-push frame with the same key (SDK: 5 s, 2 retries)."""
        for attempt in range(retries + 1):
            if self.verbose:
                typer.echo(f"  -> {note} {raw.hex()}", err=True)
            await self._write(raw, note=note)
            t0 = time.time()
            while time.time() - t0 < timeout:
                try:
                    f = await asyncio.wait_for(self.frames.get(), timeout=max(0.05, timeout - (time.time() - t0)))
                except asyncio.TimeoutError:
                    break
                if f.key == key and not f.is_push:
                    return f
            if attempt < retries:
                self.ev.log(kind="retry", key=f"{key:04x}", attempt=attempt + 1)
        return None

    async def drain(self, seconds: float):
        t0 = time.time()
        while time.time() - t0 < seconds:
            try:
                await asyncio.wait_for(self.frames.get(), timeout=max(0.05, seconds - (time.time() - t0)))
            except asyncio.TimeoutError:
                break

    # ── commands ───────────────────────────────────────────────────────────────
    async def init(self, password: str = "0000") -> dict:
        """SDK initialize(): 0302/20 session → 0202 timezone → 0201 time → 0263 function menu (→ 0304 password if flagged)."""
        out: dict[str, Any] = {}
        f = await self.cmd(C.enc_session(), C.KEY_SESSION, note="session")
        out["session"] = f.data.hex() if f else None
        out["timezone_ack"] = (await self.cmd(C.enc_timezone(), C.KEY_TIMEZONE, note="timezone")) is not None
        out["time_ack"] = (await self.cmd(C.enc_time(), C.KEY_SET_TIME, note="settime")) is not None
        m = await self.cmd(C.enc_get(C.KEY_FUNCTION_MENU), C.KEY_FUNCTION_MENU, note="menu")
        if m is not None:
            self.menu = m.data
            out["menu"] = C.dec_menu(m)
            if out["menu"].get("requires_password"):
                p = await self.cmd(C.enc_password(password), C.KEY_PASSWORD, note="password")
                out["password"] = p.data.hex() if p else None
        self.initialized = out["session"] is not None
        self.ev.log(kind="init", **{k: v for k, v in out.items() if k != "menu"})
        return out

    async def ensure_init(self):
        if not self.initialized:
            await self.init()

    async def battery(self) -> dict:
        await self.ensure_init()
        f = await self.cmd(C.enc_get(C.KEY_POWER), C.KEY_POWER, note="power")
        if f is None:
            raise RuntimeError("no 0203 reply")
        d = C.dec_power(f)
        self.ev.log(kind="battery", **d)
        return d

    async def info(self) -> dict:
        await self.ensure_init()
        f = await self.cmd(C.enc_get(C.KEY_FIRMWARE), C.KEY_FIRMWARE, note="firmware")
        fw = C.dec_firmware(f) if f else None
        v = await self.cmd(C.enc_get(C.KEY_VIBRATION_COUNT), C.KEY_VIBRATION_COUNT, note="vibration-level")
        out = dict(name=self.dev.name, address=self.dev.address, firmware=fw, battery=await self.battery(),
                   vibration=dict(level=v.data[0], count=v.data[1]) if v and len(v.data) >= 2 else None,
                   menu=C.dec_menu_bytes(self.menu) if self.menu else None)
        self.ev.log(kind="info", **{k: out[k] for k in ("firmware", "vibration")})
        return out

    async def steps(self) -> dict:
        await self.ensure_init()
        f = await self.cmd(C.enc_get(C.KEY_TODAY_STEPS), C.KEY_TODAY_STEPS, note="today-steps")
        if f is None:
            raise RuntimeError("no 051A reply")
        d = C.dec_today_steps(f) or {"raw": f.data.hex()}
        self.ev.log(kind="steps", **d)
        return d

    async def set_time(self) -> dict:
        await self.ensure_init()
        tz = await self.cmd(C.enc_timezone(), C.KEY_TIMEZONE, note="timezone")
        t = await self.cmd(C.enc_time(), C.KEY_SET_TIME, note="settime")
        d = dict(timezone_ack=tz is not None, time_ack=t is not None, local=time.strftime("%Y-%m-%d %H:%M:%S"))
        self.ev.log(kind="settime", **d)
        return d

    async def find(self, level: int | None = None, count: int | None = None) -> dict:
        """Vibrate: 0234 [01] find-device. Optionally set 020B [level 1..3, count 1..?] first (fw 2.3.8 acks it)."""
        await self.ensure_init()
        out: dict[str, Any] = {}
        if level is not None or count is not None:
            cur = await self.cmd(C.enc_get(C.KEY_VIBRATION_COUNT), C.KEY_VIBRATION_COUNT, note="vibration-level")
            lv = level if level is not None else (cur.data[0] if cur and cur.data else 3)
            ct = count if count is not None else (cur.data[1] if cur and len(cur.data) > 1 else 3)
            s = await self.cmd(C.encode(C.KEY_VIBRATION_COUNT, C.KF_SET, bytes([lv, ct])), C.KEY_VIBRATION_COUNT, note="set-vibration-level")
            out["set_level"] = dict(level=lv, count=ct, ack=s is not None)
        f = await self.cmd(C.enc_find_device(), C.KEY_FIND_DEVICE, note="find-device")
        out["find_ack"] = f is not None
        self.ev.log(kind="find", **out)
        return out

    async def vibrate_control(self, mode: int, strength: int, group: int = 0, freq: int = 0, pause: int = 0) -> dict:
        """0613 protocol-2.3.3 pattern control — needs menu supportVibrationControl; fw 2.3.8 ignores it (no reply)."""
        await self.ensure_init()
        f = await self.cmd(C.enc_vibration(mode, strength, group, freq, pause), C.KEY_VIBRATION_CONTROL, timeout=3, retries=0, note="vibration-control")
        d = dict(mode=mode, strength=strength, ack=f is not None)
        self.ev.log(kind="vibrate-control", **d)
        return d

    async def measure(self, kind: int, seconds: float, on_sample: Callable[[dict], None] | None = None) -> dict:
        """0609 [type 05 01] start → 02xx value rows (one per reading) + 0609 [type 05 status] → 0609 [type 05 00] stop.
        status 0 right after start with no rows = ring not worn (observed fw 2.3.8)."""
        await self.ensure_init()
        rows: list[dict] = []
        statuses: list[dict] = []
        f = await self.cmd(C.enc_measure(kind, True), C.KEY_MEASURE, note=f"measure-{kind:02x}-on")
        t0 = time.time()
        while time.time() - t0 < seconds:
            try:
                fr = await asyncio.wait_for(self.frames.get(), timeout=1.0)
            except asyncio.TimeoutError:
                continue
            for row in C.dec_live(fr):
                rows.append(row)
                self.ev.log(kind="live", metric=row["kind"], ts_sample=row["ts"], value=row["value"])
                if on_sample:
                    on_sample(row)
            st = C.dec_measure_status(fr)
            if st and st["type"] == kind:
                statuses.append(st)
                self.ev.log(kind="measure-status", **st)
                if st["completed"] and (rows or time.time() - t0 > 2.0):
                    break
        await self.cmd(C.enc_measure(kind, False), C.KEY_MEASURE, note=f"measure-{kind:02x}-off")
        d = dict(type=kind, start_ack=f is not None, samples=len(rows), statuses=statuses,
                not_worn=(not rows and any(s["completed"] for s in statuses) and time.time() - t0 < 3.0))
        self.ev.log(kind="measure-done", **d)
        d["rows"] = rows
        return d

    async def history(self, key: int, delete: bool = False, max_pages: int = 64) -> dict:
        """SDK syncGetGetDelete: GET (keyFlag 10) pages until an empty one, then DELETE (keyFlag 30) — delete CONSUMES the
        ring's copy (RWfit will not see it afterwards), so it is opt-in. Without delete we stop when a page repeats."""
        await self.ensure_init()
        pages: list[bytes] = []
        seen: set[bytes] = set()
        for _ in range(max_pages):
            f = await self.cmd(C.enc_get(key), key, note=f"hist-{key:04x}")
            if f is None:
                break
            if not f.data:
                break
            if f.data in seen:
                break
            seen.add(f.data)
            pages.append(f.data)
        deleted = False
        if delete:
            d = await self.cmd(C.encode(key, C.KF_DEL), key, note=f"hist-del-{key:04x}")
            deleted = d is not None
        body = b"".join(pages)
        out = dict(key=f"{key:04x}", pages=len(pages), bytes=len(body), deleted=deleted,
                   records=C.dec_history(key, body))
        self.ev.log(kind="history", key=out["key"], pages=out["pages"], bytes=out["bytes"], deleted=deleted, raw=body.hex())
        return out


# ── typer sub-app: `ring-cli sy15 …` ───────────────────────────────────────────────────────────────
sy15_app = typer.Typer(no_args_is_help=True, add_completion=False, help="RWfit SY15-B ring (RW SDK v2 protocol).")
ADDR = typer.Option(None, "--address", "-a", help="CoreBluetooth UUID of the ring (else macOS-held, else scan)")
EVID = typer.Option("evidence/sy15.jsonl", "--evidence", "-e")


def _out(x):
    print(json.dumps(x, indent=2, default=str))


async def _with(address, evidence, fn, verbose=True):
    r = await SY15Ring.attach(address, evidence, verbose=verbose)
    async with r:
        return await fn(r)


@sy15_app.command("scan")
def scan_cmd(seconds: float = 15, evidence: str = EVID):
    """Find an advertising SY15 (or report the macOS-held one)."""
    async def go():
        held = await system_connected()
        if held:
            return dict(held=[dict(address=h.address, name=h.name) for h in held])
        hit = await scan(seconds)
        if not hit:
            return dict(found=None)
        dev, adv = hit
        return dict(address=dev.address, name=adv.local_name, rssi=adv.rssi, uuids=adv.service_uuids,
                    mfr=decode_mfr(adv.manufacturer_data))
    _out(asyncio.run(go()))


@sy15_app.command()
def init(address: str = ADDR, evidence: str = EVID):
    """Session + timezone + time + function menu (the vendor's post-connect sequence)."""
    _out(asyncio.run(_with(address, evidence, lambda r: r.init())))


@sy15_app.command()
def info(address: str = ADDR, evidence: str = EVID):
    """Firmware, vibration level, battery and the function-menu feature map (0204, 020B, 0203, 0263)."""
    _out(asyncio.run(_with(address, evidence, lambda r: r.info())))


@sy15_app.command()
def battery(address: str = ADDR, evidence: str = EVID):
    """Battery level, voltage and charging (0203)."""
    _out(asyncio.run(_with(address, evidence, lambda r: r.battery())))


@sy15_app.command()
def steps(address: str = ADDR, evidence: str = EVID):
    """Today's steps, kcal and distance (051A)."""
    _out(asyncio.run(_with(address, evidence, lambda r: r.steps())))


@sy15_app.command()
def settime(address: str = ADDR, evidence: str = EVID):
    """Push this host's timezone and local wall-clock time (0202 + 0201)."""
    _out(asyncio.run(_with(address, evidence, lambda r: r.set_time())))


@sy15_app.command()
def find(level: int = typer.Option(None, help="vibration level 1..3 (020B) before buzzing"), count: int = typer.Option(None),
         address: str = ADDR, evidence: str = EVID):
    """Vibrate the ring (0234 find-device)."""
    _out(asyncio.run(_with(address, evidence, lambda r: r.find(level, count))))


@sy15_app.command()
def vibrate(mode: int = 1, strength: int = 2, group: int = 0, freq: int = 0, pause: int = 0, address: str = ADDR, evidence: str = EVID):
    """0613 pattern control (protocol 2.3.3) — unsupported on fw 2.3.8, kept for newer firmware."""
    _out(asyncio.run(_with(address, evidence, lambda r: r.vibrate_control(mode, strength, group, freq, pause))))


def _measure_cmd(kind: int, label: str):
    def run(seconds: float = 40, address: str = ADDR, evidence: str = EVID):
        async def go(r):
            d = await r.measure(kind, seconds, on_sample=lambda s: typer.echo(f"{time.strftime('%H:%M:%S')} {label} {s['value']}", err=True))
            d["values"] = [s["value"] for s in d.pop("rows")]
            return d
        _out(asyncio.run(_with(address, evidence, go)))
    return run


sy15_app.command("hr", help="Live heart rate for N seconds (0609 type 3 → 0224 rows).")(_measure_cmd(C.MEASURE_HR, "HR"))
sy15_app.command("spo2", help="Live SpO2 (0609 type 9 → 024E rows).")(_measure_cmd(C.MEASURE_SPO2, "SpO2"))
sy15_app.command("temp", help="Live temperature (0609 type 8 → 0230 rows).")(_measure_cmd(C.MEASURE_TEMP, "temp"))
sy15_app.command("hrv", help="Live HRV (0609 type 0A → 0269 rows).")(_measure_cmd(C.MEASURE_HRV, "HRV"))
sy15_app.command("stress", help="Live stress (0609 type 0D → 024F rows).")(_measure_cmd(C.MEASURE_STRESS, "stress"))


@sy15_app.command()
def sync(kinds: str = typer.Option("steps,hr,spo2,sleep", help="comma list: steps,hr,spo2,sleep,hrv,stress,temp,bp"),
         delete: bool = typer.Option(False, help="DELETE consumed pages from the ring (RWfit will not see them afterwards)"),
         address: str = ADDR, evidence: str = EVID):
    """History sync (SDK getGetDelete). Read-only unless --delete."""
    keys = {"steps": C.KEY_HIST_STEPS, "hr": C.KEY_HIST_HR, "spo2": C.KEY_HIST_SPO2, "sleep": C.KEY_HIST_SLEEP,
            "hrv": C.KEY_HIST_HRV, "stress": C.KEY_HIST_STRESS, "temp": C.KEY_HIST_TEMP, "bp": C.KEY_HIST_BP}

    async def go(r):
        out = {}
        for k in [x.strip() for x in kinds.split(",") if x.strip()]:
            out[k] = await r.history(keys[k], delete=delete)
        return out
    _out(asyncio.run(_with(address, evidence, go)))


@sy15_app.command()
def raw(key: str, key_flag: str = "10", payload_hex: str = "", address: str = ADDR, evidence: str = EVID):
    """Send one frame: key as hex u16 (e.g. 0203), keyFlag hex, payload hex. Replies printed."""
    async def go(r):
        await r.ensure_init()
        k = int(key, 16)
        f = await r.cmd(C.encode(k, int(key_flag, 16), bytes.fromhex(payload_hex)), k, note="raw")
        return dict(reply=None if f is None else dict(flag=f.flag, key=f"{f.key:04x}", kf=f.key_flag, data=f.data.hex()))
    _out(asyncio.run(_with(address, evidence, go)))


@sy15_app.command()
def listen(seconds: float = 60, address: str = ADDR, evidence: str = EVID):
    """Subscribe and print every frame (pushes included) for N seconds."""
    async def go(r):
        await r.ensure_init()
        n = 0

        def cb(f):
            nonlocal n
            n += 1
            print(json.dumps(dict(flag=f.flag, key=f"{f.key:04x}", kf=f.key_flag, data=f.data.hex(), live=C.dec_live(f))))
        r.listeners.append(cb)
        await asyncio.sleep(seconds)
        return dict(frames=n)
    _out(asyncio.run(_with(address, evidence, go)))
