from ring import codec
from ring.codec import Cmd, build, parse, decode
from ring.transport import decode_mfr
from ring import export as X


def test_apk_hr_vector():
    f = parse(bytes.fromhex("fefc0b00010001000700" "29fa65690000" "5f"))
    assert (f.cmd, f.idx, f.total) == (11, 1, 1)
    assert decode(f.cmd, f.payload)["heart_rate"] == 95


def test_roundtrip_and_header():
    b = build(Cmd.GET_BATTERY, b"\x00\x00")
    assert b.hex() == "fefc06000100010002000000"
    assert parse(b).payload == b"\x00\x00"


def test_bad_magic_and_len():
    import pytest
    with pytest.raises(ValueError):
        parse(bytes.fromhex("fefd06000100010000"))
    with pytest.raises(ValueError):
        parse(bytes.fromhex("fefc0600010001000500" "00"))


def test_device_ts_roundtrip():
    now = 1_789_830_000
    assert codec.read_device_ts(codec.device_ts(now)) == now


def test_decoders():
    assert decode(Cmd.GET_BATTERY, bytes([63, 1])) == {"battery_percent": 63, "charging": 1}
    di = decode(Cmd.GET_DEVICE_INFO, bytes.fromhex("1001" "73010600088d" "eb22" "7401"))
    assert di["mac_address"] == "73:01:06:00:08:8D" and di["manufacturer_code"] == "22EB"
    ts = codec.device_ts(1_789_830_000)
    items = decode(Cmd.GET_STEP_HISTORY, ts + bytes.fromhex("3c00" "e8030000" "0a00" "9001") + b"\xff" * 16)["items"]
    assert items == [{"timestamp": 1_789_830_000, "duration": 60, "steps": 1000, "calories": 10, "distance": 400}]
    sl = decode(Cmd.GET_SLEEP, ts + bytes([2, 7]))["items"][0]
    assert (sl["sleepQuality"], sl["moveIntensity"]) == (2, 7)
    hr = decode(Cmd.GET_HEALTH_RECORD, ts + bytes([70, 98]) + (365).to_bytes(2, "little", signed=True) + b"\0\0\0\0")["items"][0]
    assert (hr["heart_rate"], hr["spo2"], hr["temperature_tenths"]) == (70, 98, 365)
    assert decode(Cmd.QUERY_FEATURES, bytes([1, 1, 0, 1]))["alarm_supported"] is True


def test_mfr_mac_xor():
    mac = bytes.fromhex("73010600088d")
    raw = bytes.fromhex("0000" "7401" "00") + bytes(x ^ 0xAD for x in mac) + b"\0" * 16
    assert decode_mfr({0x22EB: raw})["mac"] == "73:01:06:00:08:8D"


def test_export_shapes():
    s = X.from_hr({"heart_rate": 95, "timestamp": 1_789_830_000})[0]
    assert (s["metric"], s["unit"], s["source"]) == ("heart_rate", "bpm", "ring") and s["ts"].endswith("Z")
    segs = X.from_sleep([dict(timestamp=1, sleepQuality=1, moveIntensity=0), dict(timestamp=2, sleepQuality=1, moveIntensity=3),
                         dict(timestamp=3, sleepQuality=2, moveIntensity=0)], "sl_x")
    assert [x["value"] for x in segs] == [2, 1] and segs[0]["session_id"] == "sl_x"


def test_button_event_is_exported():
    # codec.decode(BUTTON_EVENT) yields {"button_event": n}; the bridge must turn that into a "button" sample
    d = decode(Cmd.BUTTON_EVENT, bytes([4]))
    s = X.from_button(d, ts=1_789_830_000)
    assert [(x["metric"], x["value"], x["unit"]) for x in s] == [("button", 4, "event")]


def test_header_total_before_index():
    # multi-packet frame 2 of 5: wire = FEFC cmd(34) total(5) idx(2) len(0)
    f = parse(bytes.fromhex("fefc2200" "0500" "0200" "0000"))
    assert (f.total, f.idx) == (5, 2) and not f.last
    assert codec.Frame(0x22, b"", idx=2, total=5).encode().hex() == "fefc220005000200" + "0000"


def test_bridge_step_delta_and_battery():
    from ring.bridge import Bridge
    b = Bridge(None, "/dev/null", post=False)
    fr = codec.Frame(29, b"")
    b.on_frame(fr, {"timestamp": 100, "steps": 1000, "calories": 10, "distance": 400})
    b.on_frame(fr, {"timestamp": 160, "steps": 1030, "calories": 11, "distance": 420})
    assert sorted((s["metric"], s["value"]) for s in b.pending) == [("calories", 1), ("distance", 20), ("steps", 30)]
    b.on_frame(codec.Frame(6, b"\x5b\x01"), {"battery_percent": 91, "charging": 1})
    assert [s["metric"] for s in b.pending[-2:]] == ["battery", "charging"]


def test_audio_payload_and_ogg_roundtrip(tmp_path):
    import shutil
    import subprocess
    from ring import audio
    # a real 20 ms 16 kHz mono Opus silence-ish frame is not needed for muxing: build frames with ffmpeg if present
    ff = shutil.which("ffmpeg")
    frames = [bytes([0xF8, 0xFF, 0xFE] + [0] * 37)] * 50  # 0xF8 TOC = SILK NB 20 ms mono; padded to 40 B like the ring
    fr = codec.Frame(0x34, (1234567).to_bytes(6, "little") + b"".join(frames[:3]) + b"\x01\x02", idx=2, total=9)
    pk = audio.parse_audio_payload(fr)
    assert (pk.ts_ms, len(pk.frames), pk.remainder, pk.index, pk.total) == (1234567, 3, b"\x01\x02", 2, 9)
    out = tmp_path / "m.opus"
    n = audio.write_ogg_opus(str(out), frames, {"TITLE": "t"})
    assert n == out.stat().st_size and out.read_bytes().startswith(b"OggS")
    if ff:
        p = subprocess.run([shutil.which("ffprobe"), "-v", "error", "-show_entries", "stream=codec_name,sample_rate,channels:format=duration",
                            "-of", "csv=p=0", str(out)], capture_output=True, text=True)
        assert p.stdout.startswith("opus,48000,1") and "1.000000" in p.stdout, p.stdout + p.stderr  # decoder rate is always 48k; 50×20 ms = 1.000 s
        wav = audio.to_wav(str(out))
        assert wav and (tmp_path / "m.wav").stat().st_size > 16000 * 2 * 0.9  # ~1 s of 16-bit mono
    assert audio.audio_state_bits(0x50)["offline_done_sync_pending"] and audio.audio_state_bits(0x01)["online_recording"]


def test_system_connected_rings_is_safe_off_darwin(monkeypatch):
    import asyncio
    from ring import transport
    monkeypatch.setattr(transport.sys, "platform", "linux")
    assert asyncio.run(transport.system_connected_rings()) == []


def test_bridge_debounces_battery_and_skips_cradle_sleep():
    from ring import codec
    from ring.bridge import Bridge
    b = Bridge("x", "/tmp/_t.jsonl", post=False)
    fr = codec.Frame(codec.Cmd.GET_BATTERY, b"\x64\x01", 1, 1)
    d = dict(battery_percent=100, charging=1)
    b.on_frame(fr, d); b.on_frame(fr, d); b.on_frame(fr, d)
    assert sum(s["metric"] == "battery" for s in b.pending) == 1
    b.on_frame(fr, dict(battery_percent=99, charging=1))
    assert sum(s["metric"] == "battery" for s in b.pending) == 2
    assert b.stats["charging"] is True


def test_ogg_helpers_read_ring_ts_and_duration():
    from ring import export
    import struct
    # minimal fake: OpusHead with pre_skip 312, a comment page carrying RING_TS_MS, last page granule 48000*10+312
    head = b"OggS" + b"\x00" * 2 + struct.pack("<q", 0) + b"\x00" * 12 + b"OpusHead" + struct.pack("<BBHIhB", 1, 1, 312, 48000, 0, 0)
    tags = b"OggS" + b"\x00" * 2 + struct.pack("<q", 0) + b"\x00" * 12 + b"OpusTags" + b"RING_TS_MS=1789818700000"
    last = b"OggS" + b"\x00" * 2 + struct.pack("<q", 48000 * 10 + 312) + b"\x00" * 12
    data = head + tags + last
    assert export._ring_ts_from_ogg(data) == 1789818700.0
    assert export._ogg_duration_s(data) == 10.0


def test_raw_guard_refuses_destructive_cmds_without_consent():
    import pytest
    from ring import commands as C
    for cmd in (39, 67):
        with pytest.raises(C.DestructiveCommand):
            C.guard_raw(cmd)
        C.guard_raw(cmd, i_own_this_ring=True)  # explicit consent passes
    for cmd in (1, 4, 6, 7, 37, 0x2F, 0x3D):
        C.guard_raw(cmd)  # everyday commands are never blocked
