"""SY15 (RWfit / RW SDK v2) codec tests — every vector below is a frame captured from the real SY15-B (fw 2.3.8)
on 2026-10-05 (evidence/sy15.jsonl) or a byte-for-byte reproduction of the vendor SDK's encoder."""
from ring import sy15_codec as C


def test_crc16_arc_check_value():
    assert C.crc16_arc(b"123456789") == 0xBB3D


def test_encode_matches_sdk_frames_sent_to_the_ring():
    assert C.enc_session().hex() == "ab010007e57203022000000001"
    assert C.enc_get(C.KEY_POWER).hex() == "ab010003fca0020310"
    assert C.enc_get(C.KEY_FIRMWARE).hex() == "ab010003cca2020410"
    assert C.enc_get(C.KEY_FUNCTION_MENU).hex() == "ab010003fc88026310"
    assert C.enc_get(C.KEY_TODAY_STEPS).hex() == "ab010003ad1a051a10"
    assert C.enc_find_device().hex() == "ab010004b68102340001"
    assert C.enc_measure(C.MEASURE_HR, True).hex() == "ab010006f7ee060900030501"
    assert C.enc_measure(C.MEASURE_HR, False).hex() == "ab010006372f060900030500"
    assert C.enc_vibration(1, 2).hex() == "ab010008939e0613000102000000"


def test_reassembler_handles_split_and_coalesced_frames():
    raw = C.encode(C.KEY_POWER, C.KF_GET, bytes.fromhex("241011"), C.FLAG_ACK)
    r = C.Reassembler()
    assert r.push(b"\x00\x01" + raw[:5]) == []
    frames = r.push(raw[5:] + raw)
    assert len(frames) == 2
    f = frames[0]
    assert (f.flag, f.key, f.key_flag, f.data.hex()) == (0x11, 0x0203, 0x10, "241011")
    assert C.dec_power(f) == {"level": 36, "voltage_mv": 4113}


def test_reassembler_rejects_bad_crc_and_resyncs():
    raw = bytearray(C.encode(C.KEY_POWER, C.KF_GET, bytes.fromhex("241011"), C.FLAG_ACK))
    raw[-1] ^= 0xFF
    good = C.encode(C.KEY_POWER, C.KF_GET, bytes.fromhex("270f22"), C.FLAG_ACK)
    frames = C.Reassembler().push(bytes(raw) + good)
    assert [f.data.hex() for f in frames] == ["270f22"]
    assert C.dec_power(frames[0]) == {"level": 39, "voltage_mv": 3874}


def test_ack_for_device_request_is_empty_11_echo():
    f = C.Frame(C.FLAG_REQ, C.KEY_MEASURE, C.KF_SET, bytes.fromhex("030500"))
    assert C.ack_for(f).hex() == C.encode(C.KEY_MEASURE, C.KF_SET, b"", C.FLAG_ACK).hex()
    assert C.ack_for(f)[1] == 0x11 and len(C.ack_for(f)) == 9


def test_firmware_reply():
    f = C.Frame(0x11, C.KEY_FIRMWARE, 0x10, bytes.fromhex("02030800300040003330343630303033"))
    assert C.dec_firmware(f)["version"] == "2.3.8"
    assert f.data[8:].decode() == "30460003"  # serial tail (adv says CD30460003)


def test_measure_status_completed():
    f = C.Frame(0x01, C.KEY_MEASURE, 0x00, bytes.fromhex("030500"))
    assert C.dec_measure_status(f) == {"type": 3, "raw_status": 0, "completed": True}


def test_today_steps_header_and_hourly_rows():
    data = bytes.fromhex(
        "32556d33000000000000000000000000325453800000000000000000000000003254619000000000000000000000000032546fa0000000000000000000000000"
        "32547db000000000000000000000000032548bc0000000000000000000000000325499d00000000000000000000000003254a7e00000000000000000000000003254b5f00000000000000000000000003254c400000000000000000000000000")
    d = C.dec_today_steps(C.Frame(0x11, C.KEY_TODAY_STEPS, 0x10, data))
    assert d["steps"] == 0 and d["calories_kcal"] == 0 and d["distance_m"] == 0 and d["hourly_rows"] == 9
    # 0x32556d33 local seconds since 2000 → 2026-10-04 local
    import datetime as dt
    assert dt.datetime.fromtimestamp(d["ts"]).year == 2026


def test_live_rows_and_history_rows_share_the_six_byte_layout():
    # two HR rows as sent during the worn measurement (ts, bpm, pad)
    ts = (0x32556d33).to_bytes(4, "big")
    f = C.Frame(0x01, C.KEY_LIVE_HR, 0x00, ts + bytes([83, 0]) + ts + bytes([92, 0]))
    assert [r["value"] for r in C.dec_live(f)] == [83, 92]
    assert [r["value"] for r in C.dec_history(C.KEY_HIST_SPO2, ts + bytes([97, 0]))] == [97]
    assert C.dec_history(C.KEY_HIST_SLEEP, ts + bytes([0x11]))[0]["mode"] == 0x11


def test_menu_flags_from_the_real_ring():
    data = bytes.fromhex(
        "0001010000000101010101010101000001e6c8000000010000000100000300010000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000101010001010101010000000000000000000000")
    m = C.dec_menu_bytes(data)
    assert m["findDevice"] and m["supportMotoVibrationLevel"] and not m["supportVibrationControl"]
    assert m["hr"] and m["bloodOxy"] and m["sleep"] and m["step"] and m["hrv"] and m["pressure"]
    assert not m["temperature"] and not m["bloodPress"] and not m["requires_password"]


def test_vibration_encoder_guards():
    import pytest
    with pytest.raises(ValueError):
        C.enc_vibration(0, 2)
    with pytest.raises(ValueError):
        C.enc_vibration(1, 4)
    assert C.enc_vibration(7, 0)[-5:] == bytes([7, 0, 0, 0, 0])


def test_time_and_timezone_vectors_match_the_ios_twin():
    """Same instant as RingCodecSY15Tests.timezoneAndClockUseLocalWallClock: 2026-10-04 20:01:55 EDT = 1791158515."""
    from datetime import datetime
    from zoneinfo import ZoneInfo
    et = ZoneInfo("America/New_York")
    d = datetime.fromtimestamp(1791158515, et)
    assert C.enc_time(d)[-6:].hex() == "1a0a04140137"
    assert C.enc_timezone(d, platform=2)[-2:].hex() == "f002"
    # and the ring echoed that very wall clock in the steps header: 0x32556d33 local seconds since 2000
    assert 0x32556d33 + C.EPOCH_2000 == 1791158515 - 4 * 3600  # "20:01:55 as if UTC" = unix - 4 h (EDT)
