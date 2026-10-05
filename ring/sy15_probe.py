"""Live probe for the SY15-B (RWfit) ring from this Mac — evidence-first, every frame in/out to a JSONL.

    .venv/bin/python -m ring.sy15_probe [--address UUID] [--hr 20] [--no-vibrate] [--evidence evidence/sy15.jsonl]
"""
from __future__ import annotations

import argparse
import asyncio
import json
import time
from pathlib import Path

from bleak import BleakClient, BleakScanner

from . import sy15_codec as C

SVC = "0000a00a-0000-1000-8000-00805f9b34fb"
CH_WRITE = "0000b002-0000-1000-8000-00805f9b34fb"
CH_NOTIFY = "0000b003-0000-1000-8000-00805f9b34fb"
CID_RW = 0x06D6


def is_sy15(name, uuids, mfr) -> bool:
    n = (name or "").upper()
    return n.startswith("SY15") or CID_RW in mfr or any("a00a" in u.lower() for u in uuids)


async def system_connected(address=None):
    import sys
    if sys.platform != "darwin":
        return []
    from bleak.backends.corebluetooth.CentralManagerDelegate import CentralManagerDelegate
    from bleak.backends.device import BLEDevice
    from CoreBluetooth import CBUUID
    cmd = CentralManagerDelegate()
    await cmd.wait_until_ready()
    out = []
    for p in cmd.central_manager.retrieveConnectedPeripheralsWithServices_([CBUUID.UUIDWithString_("A00A")]):
        ident = str(p.identifier().UUIDString())
        if address and ident.upper() != address.upper():
            continue
        out.append(BLEDevice(ident, p.name(), (p, cmd)))
    return out


class Evidence:
    def __init__(self, path: str):
        self.p = Path(path)
        self.p.parent.mkdir(parents=True, exist_ok=True)

    def log(self, **kw):
        kw.setdefault("ts", time.time())
        with self.p.open("a") as f:
            f.write(json.dumps(kw) + "\n")


class SY15:
    def __init__(self, client: BleakClient, ev: Evidence):
        self.c = client
        self.ev = ev
        self.rx = C.Reassembler()
        self.frames: asyncio.Queue[C.Frame] = asyncio.Queue()
        self.pushes: list[C.Frame] = []

    def _on_notify(self, _h, data: bytearray):
        self.ev.log(dir="rx", raw=bytes(data).hex())
        for f in self.rx.push(bytes(data)):
            self.ev.log(dir="rx-frame", flag=f.flag, key=f"{f.key:04x}", kf=f.key_flag, data=f.data.hex())
            print(f"  <- {f}")
            if f.flag == C.FLAG_REQ:  # device-initiated request: ack it (SDK does, unconditionally)
                asyncio.ensure_future(self._write(C.ack_for(f), note="ack"))
            if f.is_push:
                self.pushes.append(f)
            self.frames.put_nowait(f)

    async def _write(self, raw: bytes, note: str = ""):
        self.ev.log(dir="tx", raw=raw.hex(), note=note)
        await self.c.write_gatt_char(CH_WRITE, raw, response=False)

    async def start(self):
        await self.c.start_notify(CH_NOTIFY, self._on_notify)

    async def cmd(self, raw: bytes, key: int, timeout: float = 5.0, note: str = "") -> C.Frame | None:
        """Write a 0x01 request and wait for the device frame with the same key (any flag but push)."""
        print(f"  -> {note or ''} {raw.hex()}")
        await self._write(raw, note=note)
        t0 = time.time()
        while time.time() - t0 < timeout:
            try:
                f = await asyncio.wait_for(self.frames.get(), timeout=max(0.05, timeout - (time.time() - t0)))
            except asyncio.TimeoutError:
                break
            if f.key == key and not f.is_push:
                return f
        return None

    async def drain(self, seconds: float):
        t0 = time.time()
        while time.time() - t0 < seconds:
            try:
                await asyncio.wait_for(self.frames.get(), timeout=max(0.05, seconds - (time.time() - t0)))
            except asyncio.TimeoutError:
                break


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--address", default=None)
    ap.add_argument("--hr", type=float, default=0, help="live HR seconds (0 = skip)")
    ap.add_argument("--no-vibrate", action="store_true")
    ap.add_argument("--vib-mode", type=int, default=1)
    ap.add_argument("--vib-strength", type=int, default=2)
    ap.add_argument("--settime", action="store_true")
    ap.add_argument("--evidence", default="evidence/sy15.jsonl")
    ap.add_argument("--scan", type=float, default=15)
    a = ap.parse_args()
    ev = Evidence(a.evidence)

    found = asyncio.get_event_loop().create_future()

    def cb(dev, adv):
        if found.done():
            return
        if (a.address and dev.address.upper() == a.address.upper()) or (not a.address and is_sy15(adv.local_name, adv.service_uuids, adv.manufacturer_data)):
            found.set_result((dev, adv))

    # macOS bonds these rings as a HID "Mouse" and keeps them connected (same quirk as the JY, PROTOCOL §7d):
    # attaching to the already-connected peripheral needs no advertising and steals nothing.
    held = await system_connected(a.address)
    if held:
        dev, adv = held[0], None
        print(json.dumps({"found": dev.address, "name": dev.name, "via": "system-connected"}))
        ev.log(kind="attach", address=dev.address, name=dev.name, via="system-connected")
    else:
        sc = BleakScanner(cb)
        await sc.start()
        try:
            dev, adv = await asyncio.wait_for(found, timeout=a.scan)
        except asyncio.TimeoutError:
            print(json.dumps({"ok": False, "error": "SY15 not advertising and not held by macOS (is it connected to the iPhone RWfit app?)"}))
            await sc.stop()
            return
        await sc.stop()
        mfr = {f"{k:04x}": v.hex() for k, v in adv.manufacturer_data.items()}
        print(json.dumps({"found": dev.address, "name": adv.local_name, "rssi": adv.rssi, "uuids": adv.service_uuids, "mfr": mfr}))
        ev.log(kind="adv", address=dev.address, name=adv.local_name, rssi=adv.rssi, uuids=adv.service_uuids, mfr=mfr)

    async with BleakClient(dev, timeout=20) as c:
        ev.log(kind="connect", address=dev.address, mtu=c.mtu_size)
        r = SY15(c, ev)
        await r.start()
        await asyncio.sleep(0.3)
        print("[init] session 0302/20")
        f = await r.cmd(C.enc_session(), C.KEY_SESSION, note="session")
        print("[init] timezone 0202"); f_tz = await r.cmd(C.enc_timezone(), C.KEY_TIMEZONE, note="timezone")
        print("[init] set time 0201"); f_t = await r.cmd(C.enc_time(), C.KEY_SET_TIME, note="settime")
        print("[init] function menu 0263/10"); f_menu = await r.cmd(C.enc_get(C.KEY_FUNCTION_MENU), C.KEY_FUNCTION_MENU, note="menu")
        if f_menu is not None:
            d = f_menu.data
            ev.log(kind="menu", data=d.hex(), requires_password=bool(len(d) > 0x29 and d[0x29] & 1))
            if len(d) > 0x29 and d[0x29] & 1:  # payload[0x2c] in SDK terms (-3 for the triple)
                print("[init] ring wants a password → 0304 '0000'")
                await r.cmd(C.enc_password("0000"), C.KEY_PASSWORD, note="password")
        print("[read] power 0203/10"); f_p = await r.cmd(C.enc_get(C.KEY_POWER), C.KEY_POWER, note="power")
        if f_p is not None:
            print("  battery:", C.dec_power(f_p)); ev.log(kind="battery", **C.dec_power(f_p))
        print("[read] firmware 0204/10"); f_fw = await r.cmd(C.enc_get(C.KEY_FIRMWARE), C.KEY_FIRMWARE, note="firmware")
        if f_fw is not None:
            print("  firmware:", C.dec_firmware(f_fw)); ev.log(kind="firmware", **(C.dec_firmware(f_fw) or {}))
        print("[read] today steps 051A/10"); f_s = await r.cmd(C.enc_get(C.KEY_TODAY_STEPS), C.KEY_TODAY_STEPS, note="today-steps")
        if f_s is not None:
            print("  steps:", C.dec_today_steps(f_s)); ev.log(kind="steps", **(C.dec_today_steps(f_s) or {"raw": f_s.data.hex()}))
        if not a.no_vibrate:
            print("[act] find device 0234 [01] (should vibrate)")
            f_fd = await r.cmd(C.enc_find_device(), C.KEY_FIND_DEVICE, note="find-device")
            ev.log(kind="find-device", acked=f_fd is not None, reply=(f_fd.data.hex() if f_fd else None))
            await asyncio.sleep(2.5)
            print(f"[act] vibration control 0613 mode={a.vib_mode} strength={a.vib_strength}")
            f_v = await r.cmd(C.enc_vibration(a.vib_mode, a.vib_strength), C.KEY_VIBRATION_CONTROL, note="vibrate")
            ev.log(kind="vibrate", mode=a.vib_mode, strength=a.vib_strength, acked=f_v is not None, reply=(f_v.data.hex() if f_v else None))
        if a.hr > 0:
            print(f"[live] HR measure on for {a.hr}s (0609 [03 05 01])")
            f_m = await r.cmd(C.enc_measure(C.MEASURE_HR, True), C.KEY_MEASURE, note="measure-hr-on")
            ev.log(kind="measure-on", acked=f_m is not None)
            t0 = time.time(); n = 0
            while time.time() - t0 < a.hr:
                try:
                    f = await asyncio.wait_for(r.frames.get(), timeout=1.0)
                except asyncio.TimeoutError:
                    continue
                rows = C.dec_live(f)
                for row in rows:
                    n += 1; print("  live:", row); ev.log(kind="live", **row)
                st = C.dec_measure_status(f)
                if st:
                    print("  status:", st); ev.log(kind="measure-status", **st)
                    if st["completed"] and n > 0:
                        break
            await r.cmd(C.enc_measure(C.MEASURE_HR, False), C.KEY_MEASURE, note="measure-hr-off")
            ev.log(kind="measure-off", live_rows=n)
        await r.drain(1.0)
        ev.log(kind="done", pushes=len(r.pushes))
        print(json.dumps({"ok": True, "pushes": len(r.pushes)}))


if __name__ == "__main__":
    asyncio.run(main())
