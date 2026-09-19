"""JiangYun (JY) ring frame codec — SR116-088D / LoraFit.

Frame (all little-endian, no checksum):
    magic u16 = 0xFCFE (bytes FE FC) | cmd u16 | idx u16 | total u16 | len u16 | payload[len]
Source: LoraFit APK, defpackage/hy7 (BLEProtocolManager).buildPacket / parseReceivedData.
"""
from __future__ import annotations

import struct
import time
from dataclasses import dataclass, field
from typing import Any

MAGIC = 0xFCFE
HEADER = struct.Struct("<HHHHH")
HEADER_LEN = HEADER.size  # 10


class Cmd:
    SET_TIME = 1
    SET_USER_INFO = 2
    GET_MTU = 3
    VIBRATE_LED = 4
    GET_BATTERY = 6
    OPEN_HR = 7
    CLOSE_HR = 8
    GET_SPORT_STATUS = 9
    PAUSE_RESUME_SPORT = 10
    HR_DATA = 11  # live heart-rate notification: ts6 + bpm u8
    SET_SPORT_TARGET = 12
    SET_AUX_FUNCTION = 13
    SET_TIME_FORMAT = 14
    BP_BS_HRV = 15
    SET_BP_CALIBRATION = 19
    TEMPERATURE = 20
    TEMPERATURE_DATA = 21
    SPO2 = 23
    SPO2_DATA = 24
    SET_APP_INFO = 26
    REALTIME_SPORT = 27
    SET_APP_RUNNING_INFO = 28
    GET_STEP_INFO = 29
    SET_AUTO_HR = 30
    GET_STEP_HISTORY = 33
    GET_SLEEP = 34
    GET_HEALTH_RECORD = 36
    GET_DEVICE_INFO = 37
    CONTROL_MULTI_SPORT = 38
    DEVICE_OPERATION = 39
    BUTTON_EVENT = 40
    SEND_PASTE = 41
    HEALTH_SYNC_DONE = 45
    QUERY_AUDIO_STATE = 47
    CONTROL_AUDIO_MODE = 48
    PAUSE_RESUME_AUDIO = 49
    OFFLINE_AUDIO_DATA = 52
    QUERY_FEATURES = 55
    QUERY_OFFLINE_FILE_COUNT = 61
    APP_HEARTBEAT = 62
    STOP_OFFLINE_RECORD = 63
    STOP_OFFLINE_TRANSFER = 64
    SET_ALARMS = 65
    UNBIND = 67
    DEVICE_NAME = 68  # LIVE: unsolicited on connect, payload = len u8 + ASCII BLE name (not in APK parser)
    QUERY_ALARMS = 69


@dataclass
class Frame:
    cmd: int
    payload: bytes = b""
    idx: int = 1
    total: int = 1

    def encode(self) -> bytes:
        # wire order = magic | cmd | TOTAL | INDEX | len  (hy7: log "BLE包进度 %d/%d" prints (i3, i2) = index/total)
        return HEADER.pack(MAGIC, self.cmd, self.total, self.idx, len(self.payload)) + self.payload

    @property
    def last(self) -> bool:
        return self.idx >= self.total

    def hex(self) -> str:
        return self.encode().hex()


def build(cmd: int, payload: bytes = b"") -> bytes:
    return Frame(cmd, payload).encode()


def parse_headerless(data: bytes) -> dict[str, Any] | None:
    """LIVE: ring emits a 13-byte frame without FEFC header on connect and after cmd 6:
    `0c | fw u16 | mac[6] | 3a00 | 4800` (0c = length 12). Same fields as the 0x594A manufacturer data tail."""
    if len(data) == 13 and data[0] == 0x0C:
        return dict(firmware_version=struct.unpack_from("<H", data, 1)[0],
                    mac_address=":".join(f"{x:02X}" for x in data[3:9]),
                    w1=struct.unpack_from("<H", data, 9)[0], w2=struct.unpack_from("<H", data, 11)[0])
    return None


def parse(data: bytes) -> Frame:
    if len(data) < HEADER_LEN:
        raise ValueError(f"short frame: {data.hex()}")
    magic, cmd, total, idx, n = HEADER.unpack_from(data)
    if magic != MAGIC:
        raise ValueError(f"bad magic 0x{magic:04X}: {data.hex()}")
    if len(data) != HEADER_LEN + n:
        raise ValueError(f"length mismatch len={n} frame={len(data)}: {data.hex()}")
    return Frame(cmd, bytes(data[HEADER_LEN:]), idx, total)


# ---- timestamps -------------------------------------------------------------
def _tz_offset(ts_utc: float | None = None) -> int:
    t = time.time() if ts_utc is None else ts_utc
    lt = time.localtime(t)
    return lt.tm_gmtoff


def device_ts(ts_utc: float | None = None) -> bytes:
    """6-byte LE 'device time' = UTC seconds + local tz offset (hy7.buildTimestamp/localTimeToUtcTimestamp)."""
    t = int(time.time() if ts_utc is None else ts_utc)
    return (t + _tz_offset(t)).to_bytes(6, "little")


def read_device_ts(b: bytes, off: int = 0) -> int:
    dev = int.from_bytes(b[off : off + 6], "little")
    return dev - _tz_offset(dev)


# ---- payload decoders (response side) --------------------------------------
def _all_ff(b: bytes) -> bool:
    return all(x == 0xFF for x in b)


def _items(payload: bytes, size: int, fn) -> list[dict[str, Any]]:
    out = []
    for off in range(0, len(payload) - size + 1, size):
        chunk = payload[off : off + size]
        if _all_ff(chunk):
            continue
        out.append(fn(chunk))
    return out


def decode(cmd: int, p: bytes) -> dict[str, Any]:
    """Decode a (reassembled) payload into the same keys the APK uses."""
    d: dict[str, Any] = {}
    if cmd == Cmd.SET_TIME and len(p) >= 7:
        y, mo, da, h, mi, s = struct.unpack_from("<HBBBBB", p)
        d.update(year=y, month=mo, day=da, hour=h, minute=mi, second=s)
    elif cmd == Cmd.GET_BATTERY and len(p) >= 2:
        d.update(battery_percent=p[0], charging=p[1])
    elif cmd == Cmd.TEMPERATURE_DATA and len(p) >= 8:
        raw = struct.unpack_from("<h", p, 6)[0]
        d.update(timestamp=read_device_ts(p), temperature_raw=raw, temperature_celsius=raw / 100)
    elif cmd == Cmd.SPO2_DATA and len(p) >= 7:
        d.update(timestamp=read_device_ts(p), spo2=p[6])
    elif cmd == Cmd.REALTIME_SPORT and len(p) >= 26:
        dur, steps, cal, dist, hr, temp, spo2 = struct.unpack_from("<HIHHBhB", p, 13)
        d.update(start_timestamp=read_device_ts(p), sport_type=p[6], current_timestamp=read_device_ts(p, 7),
                 duration=dur, steps=steps, calories=cal, distance=dist, heart_rate=hr,
                 temperature_celsius=temp / 10, spo2=spo2)
    elif cmd == Cmd.GET_STEP_INFO and len(p) >= 14:
        steps, cal, dist = struct.unpack_from("<IHH", p, 6)
        d.update(timestamp=read_device_ts(p), steps=steps, calories=cal, distance=dist)
    elif cmd == Cmd.GET_STEP_HISTORY:
        d["items"] = _items(p, 16, lambda c: dict(zip(
            ("timestamp", "duration", "steps", "calories", "distance"),
            (read_device_ts(c), *struct.unpack_from("<HIHH", c, 6)))))
    elif cmd == Cmd.GET_SLEEP:
        d["items"] = _items(p, 8, lambda c: dict(timestamp=read_device_ts(c), sleepQuality=c[6], moveIntensity=c[7]))
    elif cmd == Cmd.GET_HEALTH_RECORD:
        d["items"] = _items(p, 14, lambda c: dict(timestamp=read_device_ts(c), heart_rate=c[6], spo2=c[7],
                                                  temperature_tenths=struct.unpack_from("<h", c, 8)[0],
                                                  extra_u32=struct.unpack_from("<I", c, 10)[0]))
    elif cmd == Cmd.GET_DEVICE_INFO and len(p) >= 12:
        fw = struct.unpack_from("<H", p)[0]
        mac = ":".join(f"{x:02X}" for x in p[2:8])
        mfr, model = struct.unpack_from("<HH", p, 8)
        d.update(firmware_version=fw, mac_address=mac, manufacturer_code=f"{mfr:04X}", product_model=f"{model:04X}")
    elif cmd == Cmd.BUTTON_EVENT and p:
        d["button_event"] = p[0]
    elif cmd == Cmd.HEALTH_SYNC_DONE and len(p) >= 6:
        d["timestamp"] = read_device_ts(p)
    elif cmd == Cmd.QUERY_FEATURES and len(p) >= 2:
        keys = ("remote_recording_enabled", "recording_storage_enabled", "classic_bt_supported", "alarm_supported")
        d.update({k: bool(p[i]) for i, k in enumerate(keys) if i < len(p)})
    elif cmd == Cmd.QUERY_OFFLINE_FILE_COUNT and len(p) >= 2:
        d["offline_file_count"] = struct.unpack_from("<H", p)[0]
    elif cmd == Cmd.QUERY_ALARMS:
        d["alarms"] = [dict(enabled=p[i] == 1, hour=p[i + 1], minute=p[i + 2], repeat_mask=p[i + 3] & 0x7F)
                       for i in range(0, len(p) - 3, 4) if any(p[i:i + 4])]
    elif cmd == Cmd.DEVICE_NAME and p and len(p) >= 1 + p[0]:
        d["name"] = p[1:1 + p[0]].decode("ascii", "replace")
    elif cmd in (Cmd.SET_ALARMS, Cmd.UNBIND) and p:
        d["result"] = p[0]
    elif cmd == Cmd.PAUSE_RESUME_SPORT and len(p) >= 2:
        d.update(current_sport_id=p[0], pause_status=p[1])
    elif cmd == Cmd.HR_DATA and len(p) >= 7:
        d.update(timestamp=read_device_ts(p), heart_rate=p[6])
    elif cmd in (42, 43) and len(p) >= 6:
        d["timestamp"] = read_device_ts(p)
    return d
