"""SY15-B (RWfit / Shenzhen Ruiwo "RW SDK v2") wire codec — pure functions, no BLE.

Frame (both directions), every multi-byte field big-endian:

    AB  flag  lenHi lenLo  crcHi crcLo  payload...
    payload = keyHi keyLo keyFlag data...          (len = payload length, >= 3)
    crc     = CRC-16/ARC over the payload          (poly 0xA001 reflected, init 0, no xorout)

flag: 0x01 request (device answers with a 0x11 frame carrying the same key and expects nothing back),
      0x11 ack/reply (we must answer every 0x01 frame FROM the device with an empty 0x11 echo of its key+keyFlag),
      0x21 unsolicited push (never acked).
keyFlag: 0x00 set · 0x10 get · 0x20 bind/session variant · 0x30 delete/second-sync variant.

Source of truth: RWFitSDK/RW_weixi_miniprogram_sdk rw-ble-sdk.min.js (RW_SDK_V2.0.0_20260930) and
RWFitSDK/RW_iOS_SDK DHBleCommandEnums.h — see docs/PROTOCOL-SY15.md for the line-level citations.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

MAGIC = 0xAB
FLAG_REQ = 0x01
FLAG_ACK = 0x11
FLAG_PUSH = 0x21

KF_SET = 0x00
KF_GET = 0x10
KF_BIND = 0x20
KF_DEL = 0x30

# keys (u16, DHBleCommandEnums.h names)
KEY_SET_TIME = 0x0201
KEY_TIMEZONE = 0x0202
KEY_POWER = 0x0203
KEY_FIRMWARE = 0x0204
KEY_VIBRATION_COUNT = 0x020B
KEY_HR_AUTO = 0x0216
KEY_LIVE_HR = 0x0224
KEY_LIVE_TEMP = 0x0230
KEY_LIVE_BP = 0x0231
KEY_FIND_DEVICE = 0x0234       # BLE_KEY_FIND_WATCH "找手表命令"
KEY_LIVE_STEPS = 0x024D
KEY_LIVE_SPO2 = 0x024E
KEY_LIVE_STRESS = 0x024F
KEY_FUNCTION_MENU = 0x0263
KEY_LIVE_HRV = 0x0269
KEY_SESSION = 0x0302            # initialize(): update(0x0302, [0,0,0,1], keyFlag 0x20)
KEY_PASSWORD = 0x0304
KEY_HIST_STEPS = 0x0502
KEY_HIST_HR = 0x0503
KEY_HIST_SLEEP = 0x0505
KEY_HIST_SPO2 = 0x0509
KEY_TODAY_STEPS = 0x051A
KEY_MEASURE = 0x0609            # [type, 0x05, enable]
KEY_VIBRATION_CONTROL = 0x0613  # [mode, strength, groupCount, frequency, pause]

MEASURE_HR = 0x03
MEASURE_BP = 0x04
MEASURE_TEMP = 0x08
MEASURE_SPO2 = 0x09
MEASURE_HRV = 0x0A
MEASURE_STRESS = 0x0D

EPOCH_2000 = 946_684_800  # history/live timestamps count seconds since 2000-01-01 in LOCAL wall-clock time

LIVE_KEYS = {
    KEY_LIVE_HR: "heart_rate", KEY_LIVE_SPO2: "spo2", KEY_LIVE_HRV: "hrv", KEY_LIVE_BP: "blood_pressure",
    KEY_LIVE_STRESS: "stress", KEY_LIVE_TEMP: "temperature", KEY_LIVE_STEPS: "steps",
}


def crc16_arc(data: bytes) -> int:
    crc = 0
    for b in data:
        crc ^= b
        for _ in range(8):
            crc = (crc >> 1) ^ 0xA001 if crc & 1 else crc >> 1
    return crc & 0xFFFF


@dataclass
class Frame:
    flag: int
    key: int
    key_flag: int
    data: bytes

    @property
    def payload(self) -> bytes:
        return bytes([self.key >> 8, self.key & 0xFF, self.key_flag]) + self.data

    @property
    def is_push(self) -> bool:
        return self.flag == FLAG_PUSH

    @property
    def is_ack(self) -> bool:
        return self.flag == FLAG_ACK

    def __str__(self) -> str:  # pragma: no cover
        return f"Frame(flag={self.flag:02x} key={self.key:04x} kf={self.key_flag:02x} data={self.data.hex()})"


def encode(key: int, key_flag: int = KF_SET, data: bytes = b"", flag: int = FLAG_REQ) -> bytes:
    payload = bytes([key >> 8, key & 0xFF, key_flag & 0xFF]) + bytes(data)
    crc = crc16_arc(payload)
    return bytes([MAGIC, flag, len(payload) >> 8, len(payload) & 0xFF, crc >> 8, crc & 0xFF]) + payload


def ack_for(f: Frame) -> bytes:
    """The empty 0x11 echo the SDK writes back for every 0x01 frame the device sends (queue.handleFrame)."""
    return encode(f.key, f.key_flag, b"", FLAG_ACK)


class Reassembler:
    """Byte-stream → validated frames; tolerant of split, coalesced and garbage bytes (SDK class Vb)."""

    def __init__(self, max_payload: int = 0x2000):
        self.buf = bytearray()
        self.max_payload = max_payload

    def push(self, chunk: bytes) -> list[Frame]:
        self.buf += chunk
        out: list[Frame] = []
        while self.buf:
            try:
                start = self.buf.index(MAGIC)
            except ValueError:
                self.buf.clear()
                break
            del self.buf[:start]
            if len(self.buf) < 4:
                break
            plen = self.buf[2] << 8 | self.buf[3]
            if plen < 3 or plen > self.max_payload:
                del self.buf[0]
                continue
            total = 6 + plen
            if len(self.buf) < total:
                break
            raw = bytes(self.buf[:total])
            payload = raw[6:]
            if crc16_arc(payload) == (raw[4] << 8 | raw[5]):
                out.append(Frame(raw[1], payload[0] << 8 | payload[1], payload[2], payload[3:]))
                del self.buf[:total]
            else:
                del self.buf[0]
        return out


# ── encoders ───────────────────────────────────────────────────────────────────────────────────────

def enc_session() -> bytes:
    return encode(KEY_SESSION, KF_BIND, bytes([0, 0, 0, 1]))


def enc_timezone(now: datetime | None = None, platform: int = 2) -> bytes:
    """[int8 quarter-hours east of UTC, platform] — platform 1 = iOS, 2 = Android/other (SDK FZ)."""
    now = now or datetime.now().astimezone()
    q = round(now.utcoffset().total_seconds() / 900)
    return encode(KEY_TIMEZONE, KF_SET, bytes([q & 0xFF, platform]))


def enc_time(now: datetime | None = None) -> bytes:
    now = now or datetime.now()
    return encode(KEY_SET_TIME, KF_SET, bytes([(now.year - 2000) & 0xFF, now.month, now.day, now.hour, now.minute, now.second]))


def enc_get(key: int) -> bytes:
    return encode(key, KF_GET)


def enc_find_device() -> bytes:
    return encode(KEY_FIND_DEVICE, KF_SET, bytes([1]))


def enc_vibration(mode: int, strength: int, group_count: int = 0, frequency: int = 0, pause: int = 0) -> bytes:
    """SDK V3(): strength 0..3 (0 = stop, then mode 0..255); mode 1..15 single pattern, 255 = loop with
    groupCount 1..15 / frequency 1..10 / pause 1..255."""
    if not 0 <= strength <= 3:
        raise ValueError("strength must be 0..3")
    if strength == 0:
        return encode(KEY_VIBRATION_CONTROL, KF_SET, bytes([mode & 0xFF, 0, 0, 0, 0]))
    if not (1 <= mode <= 15 or mode == 255):
        raise ValueError("mode must be 1..15 or 255")
    return encode(KEY_VIBRATION_CONTROL, KF_SET, bytes([mode, strength, group_count, frequency, pause]))


def enc_measure(kind: int, enable: bool) -> bytes:
    return encode(KEY_MEASURE, KF_SET, bytes([kind, 0x05, 1 if enable else 0]))


def enc_password(pw: str = "0000") -> bytes:
    if len(pw) != 4 or not pw.isdigit():
        raise ValueError("password must be 4 ASCII digits")
    return encode(KEY_PASSWORD, KF_SET, pw.encode("ascii"))


# ── decoders ───────────────────────────────────────────────────────────────────────────────────────

def dec_power(f: Frame) -> dict:
    d = f.data
    out = {"level": d[0] if len(d) > 0 else -1}
    if len(d) >= 3:
        out["voltage_mv"] = d[1] << 8 | d[2]
    if len(d) >= 4:
        out["charging"] = d[3] != 0
    return out


def dec_firmware(f: Frame) -> dict | None:
    d = f.data
    if len(d) < 3:
        return None
    return {"version": f"{d[0]}.{d[1]}.{d[2]}", "raw": d.hex()}


def local_ts(secs_since_2000_local: int) -> int:
    """Device stamps are LOCAL wall-clock seconds since 2000-01-01 → unix epoch (SDK VM())."""
    off = datetime.now().astimezone().utcoffset().total_seconds()
    return int(secs_since_2000_local + EPOCH_2000 - off)


def dec_live(f: Frame) -> list[dict]:
    """02xx live/history-style records: repeated [ts u32, value u8/u16...] 6-byte rows (SDK Vf)."""
    kind = LIVE_KEYS.get(f.key)
    if kind is None:
        return []
    rows = []
    d = f.data
    i = 0
    while i + 6 <= len(d):
        ts = local_ts(int.from_bytes(d[i:i + 4], "big"))
        if kind == "blood_pressure":
            val = {"sys": d[i + 4], "dia": d[i + 5]}
        elif kind == "temperature":
            val = d[i + 4] + (d[i + 5] // 10) / 10
        else:
            val = d[i + 4]
        rows.append({"kind": kind, "ts": ts, "value": val})
        i += 6
    return rows


def dec_today_steps(f: Frame) -> dict | None:
    """051A: [ts u32, ? u8, steps u24, calorie*10 u32, distance*10000 u32] + 16-byte hourly rows (SDK VJ)."""
    d = f.data
    if len(d) < 16:
        return None
    return {
        "ts": local_ts(int.from_bytes(d[0:4], "big")),
        "steps": int.from_bytes(d[5:8], "big"),
        "calories_kcal": int.from_bytes(d[8:12], "big") // 10,
        "distance_m": int.from_bytes(d[12:16], "big") // 10000,
        "hourly_rows": (len(d) - 16) // 16,
    }


def dec_measure_status(f: Frame) -> dict | None:
    d = f.data
    if f.key != KEY_MEASURE or len(d) < 3:
        return None
    return {"type": d[0], "raw_status": d[2], "completed": d[2] == 0}


# ── function menu (0263) and history ────────────────────────────────────────────────────────────

KEY_HIST_BP = 0x0504
KEY_HIST_TEMP = 0x0508
KEY_HIST_HRV = 0x050A
KEY_HIST_STRESS = 0x050D

# SDK VN(): payload offsets (payload includes the 3-byte triple; data offset = payload offset - 3), bit n of that byte.
MENU_BITS = {
    "addressBook": (0x03, 0), "msgNotification": (0x04, 0), "takePhoto": (0x05, 0), "dnd": (0x06, 0), "ledLight": (0x07, 0),
    "wearDir": (0x08, 0), "healthMonitor": (0x0A, 0), "setBtName": (0x0B, 0), "findDevice": (0x0C, 0), "recovery": (0x0D, 0),
    "powerOff": (0x0E, 0), "alarm": (0x19, 0), "appFrontAndBack": (0x1E, 0), "supportHrReminder": (0x20, 0),
    "supportBoReminder": (0x20, 1), "supportUnitSetting": (0x21, 2), "supportMotoVibrationLevel": (0x22, 0),
    "supportAlarmVibrationDuration": (0x22, 1), "supportVibrationInterval": (0x22, 2), "supportVibrationControl": (0x22, 5),
    "supportSensorRawACC": (0x23, 0), "supportSensorRawPPG": (0x23, 1), "supportPPGMonitoring": (0x25, 0),
    "supportTemperatureMonitoring": (0x25, 1), "supportRecording": (0x26, 0), "supportDevicePasswordAuth": (0x2C, 0),
    "supportDeviceChallenge": (0x2C, 1), "healthDataSwitchEnabled": (0x53, 0),
    "step": (0x54, 0), "hr": (0x55, 0), "bloodPress": (0x56, 0), "sleep": (0x57, 0), "workout": (0x58, 0), "bloodOxy": (0x59, 0),
    "hrv": (0x5A, 0), "pressure": (0x5B, 0), "bloodSugar": (0x5C, 0), "temperature": (0x5E, 0),
}


def dec_menu_bytes(data: bytes) -> dict:
    """0263 reply → feature flags (SDK VN; payload must be ≥ 0x5F bytes = data ≥ 0x5C)."""
    out: dict = {"length": len(data), "raw": data.hex()}
    if len(data) < 0x5C:
        out["short"] = True
    flags = {}
    for name, (off, bit) in MENU_BITS.items():
        i = off - 3
        flags[name] = bool(len(data) > i and (data[i] >> bit) & 1)
    health_on = flags.pop("healthDataSwitchEnabled")
    for k in ("step", "hr", "bloodPress", "sleep", "workout", "bloodOxy", "hrv", "pressure", "bloodSugar", "temperature"):
        flags[k] = health_on and flags[k]
    out.update(flags)
    out["activityDataInterval"] = data[0x2B - 3] if len(data) > 0x2B - 3 and data[0x2B - 3] > 0 else 60
    out["requires_password"] = flags["supportDevicePasswordAuth"]
    return out


def dec_menu(f: Frame) -> dict:
    return dec_menu_bytes(f.data)


HIST_KINDS = {KEY_HIST_HR: "heart_rate", KEY_HIST_SPO2: "spo2", KEY_HIST_HRV: "hrv", KEY_HIST_STRESS: "stress",
              KEY_HIST_TEMP: "temperature", KEY_HIST_BP: "blood_pressure"}


def dec_history(key: int, body: bytes) -> list[dict]:
    """Joined history pages (data after the triple) → records.
    05xx vitals: 6-byte rows like live (SDK Vf). 0502 steps: 16-byte hourly rows (SDK Vg). 0505 sleep: 5-byte rows
    [ts u32, mode] (SDK VI) — kept raw-ish: mode 1 deep, 2 light, 3/0 awake, 4 rem, 0x11 session start, 0x22 session end."""
    out: list[dict] = []
    if key in HIST_KINDS:
        kind = HIST_KINDS[key]
        i = 0
        while i + 6 <= len(body):
            ts = local_ts(int.from_bytes(body[i:i + 4], "big"))
            if kind == "blood_pressure":
                val = {"sys": body[i + 4], "dia": body[i + 5]}
            elif kind == "temperature":
                val = body[i + 4] + (body[i + 5] // 10) / 10
            else:
                val = body[i + 4]
            if val and val != 0:
                out.append({"kind": kind, "ts": ts, "value": val})
            i += 6
    elif key == KEY_HIST_STEPS:
        i = 0
        while i + 16 <= len(body):
            out.append({"kind": "steps_hour", "ts": local_ts(int.from_bytes(body[i:i + 4], "big")),
                        "steps": int.from_bytes(body[i + 5:i + 8], "big"),
                        "calories_kcal": int.from_bytes(body[i + 8:i + 12], "big") // 10,
                        "distance_m": int.from_bytes(body[i + 12:i + 16], "big") // 10000})
            i += 16
    elif key == KEY_HIST_SLEEP:
        i = 0
        while i + 5 <= len(body):
            out.append({"kind": "sleep", "ts": local_ts(int.from_bytes(body[i:i + 4], "big")), "mode": body[i + 4]})
            i += 5
    return out
