"""bleak transport for the JY ring: connect, dump GATT, write 33F3, collect 33F4 notifications, reassemble frames.

Every raw frame in/out is appended to an evidence JSONL (default evidence/raw.jsonl).
"""
from __future__ import annotations

import asyncio
import sys
import json
import time
from pathlib import Path
from typing import Any, Callable

from bleak import BleakClient, BleakScanner
from bleak.backends.device import BLEDevice

from . import codec

SVC = "000056ff-0000-1000-8000-00805f9b34fb"
PASSTHROUGH_CMDS = {0x32, 0x33, 0x34}  # online/offline Opus packet streams
CH_WRITE = "000033f3-0000-1000-8000-00805f9b34fb"
CH_NOTIFY = "000033f4-0000-1000-8000-00805f9b34fb"
CH_BATTERY = "00002a19-0000-1000-8000-00805f9b34fb"
CID = 0x22EB
CID_JY = 0x594A  # "JY" — what ring 2 actually advertises: mac[6] + 98 00 3a 00 48 00 01 01 00 00 00 00


def is_ring(name: str | None, uuids: list[str], mfr: dict[int, bytes]) -> bool:
    n = (name or "").upper()
    return n.startswith(("SR1", "JY-")) or any("56ff" in u.lower() for u in uuids) or CID in mfr or CID_JY in mfr


def decode_mfr(mfr: dict[int, bytes]) -> dict[str, Any] | None:
    """huahen BleVendorDataParser layout: cid u16 bid u16 pid u16 state u8 mac[6]^0xAD reserve[16]."""
    if CID_JY in mfr:
        raw = mfr[CID_JY]
        return dict(cid="594A", mac=":".join(f"{x:02X}" for x in raw[:6]), tail=raw[6:].hex(), raw=raw.hex())
    raw = mfr.get(CID)
    if raw is None:
        return None
    b = bytes([CID & 0xFF, CID >> 8]) + raw
    if len(b) < 13:
        return {"raw": raw.hex()}
    mac = ":".join(f"{x ^ 0xAD:02X}" for x in b[7:13])
    return dict(bid=int.from_bytes(b[2:4], "little"), pid=int.from_bytes(b[4:6], "little"),
                connected=b[6], mac=mac, reserve=b[13:29].hex(), raw=raw.hex())


async def system_connected_rings(address: str | None = None) -> list[BLEDevice]:
    """Rings macOS ALREADY holds connected (it bonds them as a HID 'Mouse' — PROTOCOL §7d). Attaching to such a
    peripheral takes ~10 ms, needs no advertising and steals nothing from other centrals. macOS only."""
    if sys.platform != "darwin":
        return []
    try:
        from bleak.backends.corebluetooth.CentralManagerDelegate import CentralManagerDelegate
        from CoreBluetooth import CBUUID
    except Exception:  # noqa: BLE001
        return []
    cmd = CentralManagerDelegate()
    await cmd.wait_until_ready()
    peers = cmd.central_manager.retrieveConnectedPeripheralsWithServices_([CBUUID.UUIDWithString_("56FF")])
    out = []
    for p in peers:
        ident = str(p.identifier().UUIDString())
        if address and ident.upper() != address.upper():
            continue
        out.append(BLEDevice(ident, p.name(), (p, cmd)))
    return out


async def find_ring(timeout: float = 20.0, address: str | None = None):
    found = asyncio.get_event_loop().create_future()

    def cb(dev, adv):
        if found.done():
            return
        if address and dev.address.upper() == address.upper():
            found.set_result((dev, adv))
        elif not address and is_ring(adv.local_name, adv.service_uuids, adv.manufacturer_data):
            found.set_result((dev, adv))

    async with BleakScanner(cb):
        try:
            return await asyncio.wait_for(found, timeout)
        except asyncio.TimeoutError:
            return None


class Evidence:
    def __init__(self, path: str | Path = "evidence/raw.jsonl"):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def log(self, **rec: Any) -> None:
        rec.setdefault("ts", time.time())
        with self.path.open("a") as f:
            f.write(json.dumps(rec, default=str) + "\n")


class Ring:
    def __init__(self, address: str, evidence: Evidence | None = None, verbose: bool = False):
        self.address = address
        self.ev = evidence or Evidence()
        self.verbose = verbose
        self.client: BleakClient | None = None
        self._parts: dict[int, list[codec.Frame]] = {}
        self._waiters: dict[int, list[asyncio.Future]] = {}
        self.listeners: list[Callable[[codec.Frame, dict], None]] = []
        self.raw_listeners: list[Callable[[bytes], None]] = []
        self.write_gap = 0.3  # LoraFit spaces writes >=300 ms (hr7.H), 150 ms during audio transfer
        self._last_write = 0.0
        self._hb_task: asyncio.Task | None = None
        self.attached_to_system_link = False

    async def __aenter__(self):
        # 1) macOS already holds the (bonded) ring → attach instantly, no radio contention.
        held = await system_connected_rings(self.address)
        if held:
            target: Any = held[0]
            self.attached_to_system_link = True
        else:
            # 2) The ring stops advertising for up to ~40 s after a disconnect; scan for it first instead of failing fast.
            hit = await find_ring(45.0, address=self.address)
            target = hit[0] if hit else self.address
            if hit is None:
                self.ev.log(kind="scan_miss", address=self.address)
        self.client = BleakClient(target, timeout=20.0)
        await self.client.connect()
        self.ev.log(kind="connect", address=self.address, mtu=getattr(self.client, "mtu_size", None),
                    via="system_link" if self.attached_to_system_link else "scan")
        await self.client.start_notify(CH_NOTIFY, self._on_notify)
        return self

    def start_heartbeat(self, period: float = 2.0) -> None:
        """LoraFit sends cmd 62 every 2 s while connected (hr7.f Runnable, T=2000)."""
        async def loop():
            while self.client and self.client.is_connected:
                await self.send(62, reply=-1)
                await asyncio.sleep(period)
        self._hb_task = asyncio.get_event_loop().create_task(loop())

    def stop_heartbeat(self) -> None:
        if self._hb_task:
            self._hb_task.cancel()
            self._hb_task = None

    async def __aexit__(self, *exc):
        self.stop_heartbeat()
        if self.client and self.client.is_connected:
            try:
                await self.client.stop_notify(CH_NOTIFY)
            except Exception:
                pass
            await self.client.disconnect()
        self.ev.log(kind="disconnect", address=self.address)

    # ---- GATT dump ---------------------------------------------------------
    async def dump_gatt(self, read: bool = True) -> list[dict[str, Any]]:
        out = []
        for svc in self.client.services:
            s = dict(service=svc.uuid, description=svc.description, chars=[])
            for ch in svc.characteristics:
                c = dict(uuid=ch.uuid, handle=ch.handle, props=list(ch.properties),
                         descriptors=[d.uuid for d in ch.descriptors])
                if read and "read" in ch.properties:
                    try:
                        v = await self.client.read_gatt_char(ch)
                        c["value_hex"] = v.hex()
                        c["value_str"] = v.decode("utf-8", "replace") if all(32 <= x < 127 for x in v) else None
                    except Exception as e:  # noqa: BLE001
                        c["read_error"] = str(e)
                s["chars"].append(c)
            out.append(s)
        self.ev.log(kind="gatt", table=out)
        return out

    # ---- frames --------------------------------------------------------------
    def _on_notify(self, _h, data: bytearray) -> None:
        b = bytes(data)
        self.ev.log(kind="rx", hex=b.hex())
        for fn in self.raw_listeners:
            fn(b)
        try:
            fr = codec.parse(b)
        except ValueError as e:
            hl = codec.parse_headerless(b)
            self.ev.log(kind="rx_headerless" if hl else "rx_unparsed", hex=b.hex(), decoded=hl, error=None if hl else str(e))
            return
        if fr.cmd in PASSTHROUGH_CMDS:  # audio streams: every packet has its own ts header — never glue them
            decoded = {"audio": True, "idx": fr.idx, "total": fr.total, "bytes": len(fr.payload)}
            self.ev.log(kind="audio", cmd=fr.cmd, idx=fr.idx, total=fr.total, payload_hex=fr.payload.hex())
            if self.verbose and (fr.idx == 1 or fr.idx == fr.total or fr.idx % 50 == 0):
                print(f"<- cmd {fr.cmd:3d} audio pkt {fr.idx}/{fr.total} {len(fr.payload)} B")
            for fn in self.listeners:
                fn(fr, decoded)
            return
        parts = self._parts.setdefault(fr.cmd, [])
        parts.append(fr)
        if not fr.last:
            return
        payload = b"".join(p.payload for p in sorted(parts, key=lambda p: p.idx))
        self._parts.pop(fr.cmd, None)
        decoded = codec.decode(fr.cmd, payload)
        self.ev.log(kind="msg", cmd=fr.cmd, packets=len(parts), payload_hex=payload.hex(), decoded=decoded)
        if self.verbose:
            print(f"<- cmd {fr.cmd:3d} ({len(parts)} pkt) {payload.hex()} {decoded}")
        whole = codec.Frame(fr.cmd, payload, 1, 1)
        for fut in self._waiters.pop(fr.cmd, []):
            if not fut.done():
                fut.set_result((whole, decoded))
        for fn in self.listeners:
            fn(whole, decoded)

    async def send(self, cmd: int, payload: bytes = b"", *, reply: int | None = None, timeout: float = 5.0):
        """Write one request frame; if reply is set (cmd id to wait for; use cmd itself by default), await it."""
        frame = codec.build(cmd, payload)
        want = cmd if reply is None else reply
        fut: asyncio.Future | None = None
        if want >= 0:
            fut = asyncio.get_event_loop().create_future()
            self._waiters.setdefault(want, []).append(fut)
        self.ev.log(kind="tx", cmd=cmd, hex=frame.hex())
        if self.verbose:
            print(f"-> cmd {cmd:3d} {frame.hex()}")
        gap = self.write_gap - (time.monotonic() - self._last_write)
        if gap > 0:
            await asyncio.sleep(gap)
        await self.client.write_gatt_char(CH_WRITE, frame, response=False)
        self._last_write = time.monotonic()
        if fut is None:
            return None
        try:
            return await asyncio.wait_for(fut, timeout)
        except asyncio.TimeoutError:
            self.ev.log(kind="timeout", cmd=cmd, waited_for=want, timeout=timeout)
            return None

    async def read_battery_bas(self) -> int | None:
        try:
            v = await self.client.read_gatt_char(CH_BATTERY)
            self.ev.log(kind="bas_read", hex=v.hex(), percent=v[0])
            return v[0]
        except Exception as e:  # noqa: BLE001
            self.ev.log(kind="bas_read_error", error=str(e))
            return None
