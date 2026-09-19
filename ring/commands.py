"""One function per ring capability. Each returns the decoded reply dict (or None on timeout)."""
from __future__ import annotations

import asyncio
import struct
import time
from typing import Any

from . import codec
from .codec import Cmd
from .transport import Ring


async def set_time(r: Ring, ts_utc: float | None = None):
    return await r.send(Cmd.SET_TIME, codec.device_ts(ts_utc) + b"\x00")


async def get_battery(r: Ring):
    return await r.send(Cmd.GET_BATTERY, b"\x00\x00")


async def get_device_info(r: Ring):
    return await r.send(Cmd.GET_DEVICE_INFO)


async def get_features(r: Ring):
    return await r.send(Cmd.QUERY_FEATURES, b"\x00\x00")


async def get_mtu(r: Ring):
    return await r.send(Cmd.GET_MTU, b"\x00\x00")


async def get_steps(r: Ring):
    return await r.send(Cmd.GET_STEP_INFO)


async def _collect(r: Ring, cmd: int, done_cmd: int, day: int, timeout: float) -> dict[str, Any]:
    """History syncs (LIVE 2026-09-19): request cmd+day → 0..n item packets (each idx/total 1/1) → terminator
    `done_cmd` carrying the day's 00:00 local timestamp. Collect items until the terminator or timeout."""
    items: list[dict] = []
    raw: list[str] = []
    done: asyncio.Future = asyncio.get_event_loop().create_future()
    last = [time.monotonic()]

    def lst(fr: codec.Frame, d: dict):
        if fr.cmd == cmd:
            items.extend(d.get("items", []))
            raw.append(fr.payload.hex())
            last[0] = time.monotonic()
        elif fr.cmd == done_cmd and not done.done():
            done.set_result(d.get("timestamp"))

    r.listeners.append(lst)
    t0 = time.monotonic()
    try:
        await r.send(cmd, bytes([day]), reply=-1)
        day_start = None
        while time.monotonic() - t0 < timeout:
            if done.done():
                day_start = done.result()
                break
            # LIVE: for the in-progress day the sleep sync (34) sends its items but no 43 terminator → idle-close
            if raw and time.monotonic() - last[0] > 3.0:
                break
            await asyncio.sleep(0.1)
    finally:
        r.listeners.remove(lst)
    return dict(day=day, day_start_utc=day_start, items=items, packets=len(raw), terminated=day_start is not None)


async def get_step_history(r: Ring, day: int = 0):
    """cmd 33 (day 0 = today, 1 = yesterday…) → 16-B buckets, terminated by cmd 42."""
    return await _collect(r, Cmd.GET_STEP_HISTORY, 42, day, 20)


async def get_sleep(r: Ring, day: int = 0):
    """cmd 34 → 8-B buckets every 300 s {quality, motion}, terminated by cmd 43."""
    return await _collect(r, Cmd.GET_SLEEP, 43, day, 20)


async def get_health_record(r: Ring, day: int = 0):
    """cmd 36 → 14-B items {hr, spo2, temp/10, u32}, terminated by cmd 45."""
    return await _collect(r, Cmd.GET_HEALTH_RECORD, 45, day, 30)


async def hr_live(r: Ring, seconds: float = 30.0, on_sample=None) -> list[dict[str, Any]]:
    """Open the optical sensor, collect cmd-11 samples for `seconds`, close it."""
    samples: list[dict[str, Any]] = []

    def lst(fr: codec.Frame, d: dict):
        if fr.cmd in (Cmd.HR_DATA, Cmd.REALTIME_SPORT) and d.get("heart_rate") is not None:
            rec = dict(ts=time.time(), **d)
            samples.append(rec)
            if on_sample:
                on_sample(rec)

    r.listeners.append(lst)
    try:
        await r.send(Cmd.OPEN_HR, timeout=3)
        await asyncio.sleep(seconds)
    finally:
        r.listeners.remove(lst)
        await r.send(Cmd.CLOSE_HR, timeout=3)
    return samples


async def spo2_measure(r: Ring, seconds: float = 40.0):
    fut_samples: list[dict] = []
    r.listeners.append(lambda fr, d: fut_samples.append(d) if fr.cmd == Cmd.SPO2_DATA else None)
    try:
        await r.send(Cmd.SPO2, b"\x01", timeout=3)
        await asyncio.sleep(seconds)
    finally:
        r.listeners.pop()
        await r.send(Cmd.SPO2, b"\x00", timeout=3)
    return fut_samples


async def temperature_measure(r: Ring, seconds: float = 30.0):
    out: list[dict] = []
    r.listeners.append(lambda fr, d: out.append(d) if fr.cmd == Cmd.TEMPERATURE_DATA else None)
    try:
        await r.send(Cmd.TEMPERATURE, b"\x01", timeout=3)
        await asyncio.sleep(seconds)
    finally:
        r.listeners.pop()
        await r.send(Cmd.TEMPERATURE, b"\x00", timeout=3)
    return out


async def bp_hrv(r: Ring, a: int, b: int):
    """openCloseBpBsHrv(a, b) — semantics unknown; APK has no parser branch. Probe only."""
    return await r.send(Cmd.BP_BS_HRV, bytes([a, b]), timeout=5)


async def find_ring(r: Ring, mode: int = 1):
    """vibrateLED(mode) — the only actuator in the protocol; mode values to be enumerated live."""
    return await r.send(Cmd.VIBRATE_LED, bytes([mode]), timeout=3)


async def set_user_info(r: Ring, sex: int, age: int, height_cm: int, weight_kg: int, x: int = 0, uid: int = 0):
    return await r.send(Cmd.SET_USER_INFO, bytes([sex, age, height_cm, weight_kg, x]) + struct.pack("<Q", uid))


async def set_auto_hr(r: Ring, a: int, b: int, c: int, d: int, enabled: bool, e: int):
    return await r.send(Cmd.SET_AUTO_HR, bytes([a, b, c, d, 1 if enabled else 0, e]))


async def get_alarms(r: Ring):
    return await r.send(Cmd.QUERY_ALARMS)


async def set_alarms(r: Ring, alarms: list[tuple[bool, int, int, int]]):
    """alarms: up to 5 × (enabled, hour, minute, repeat_mask bit0..6 = Mon..Sun?)."""
    buf = bytearray()
    for i in range(5):
        if i < len(alarms):
            en, h, m, mask = alarms[i]
            buf += bytes([1 if en else 0, h, m, mask & 0x7F])
        else:
            buf += b"\x00\x00\x00\x00"
    return await r.send(Cmd.SET_ALARMS, bytes(buf))


async def audio_state(r: Ring):
    return await r.send(Cmd.QUERY_AUDIO_STATE, b"\x00\x00")


async def offline_file_count(r: Ring):
    return await r.send(Cmd.QUERY_OFFLINE_FILE_COUNT)


async def heartbeat(r: Ring):
    return await r.send(Cmd.APP_HEARTBEAT, timeout=2)


#: Commands `ring-cli raw` refuses without --i-own-this-ring (SECURITY.md): 39 deviceOperation (0 = REBOOT, 2 = FACTORY RESET),
#: 67 requestDeviceUnbind. SUOTA (service 0xFEF5) is unreachable from here by construction — the transport only ever writes 0x33F3.
DESTRUCTIVE_CMDS = {39: "deviceOperation (reboot / factory reset)", 67: "requestDeviceUnbind"}


class DestructiveCommand(PermissionError):
    pass


def guard_raw(cmd: int, i_own_this_ring: bool = False) -> None:
    """Raise unless a destructive cmd was explicitly allowed; pure so the CLI and tests share the rule."""
    if cmd in DESTRUCTIVE_CMDS and not i_own_this_ring:
        raise DestructiveCommand(f"cmd {cmd} = {DESTRUCTIVE_CMDS[cmd]} — refused; pass --i-own-this-ring to send it anyway")


async def raw(r: Ring, cmd: int, payload_hex: str = "", reply: int | None = None, i_own_this_ring: bool = False):
    guard_raw(cmd, i_own_this_ring)
    return await r.send(cmd, bytes.fromhex(payload_hex), reply=reply)


APP_ID = bytes.fromhex("6c6f72642d7468652d72696e67")[:12].ljust(12, b"\0")  # "lord-the-rin" — any 12 bytes; LoraFit uses its install UUID


async def set_app_info(r: Ring, app_id: bytes = APP_ID):
    """cmd 26: 0x00 + 12-byte app identity (SimpleDeviceId.get12ByteDeviceId(appUUID)). Not a secret."""
    return await r.send(Cmd.SET_APP_INFO, b"\x00" + app_id[:12].ljust(12, b"\0"), timeout=3)


async def handshake(r: Ring, auto_hr: bool = True, interval_min: int = 5, heartbeat: bool = True):
    """Mirror LoraFit's post-connect sequence (CardManager2.onConnected → 1 s delay → setTime, setAppInfo,
    open/closeHR, setAutoHeartRateSetting(0,0,23,59,on,interval), queryDeviceFeature → startAppHeartbeat)."""
    out = {}
    await asyncio.sleep(1.0)
    out["time"] = await set_time(r)
    out["app_info"] = await set_app_info(r)
    out["close_hr"] = await r.send(Cmd.CLOSE_HR, timeout=2)
    out["auto_hr"] = await set_auto_hr(r, 0, 0, 23, 59, auto_hr, interval_min)
    out["features"] = await get_features(r)
    out["device_info"] = await get_device_info(r)
    out["battery"] = await get_battery(r)
    if heartbeat:
        r.start_heartbeat(2.0)
    return out
