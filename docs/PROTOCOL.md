# SR116-088D ring — BLE protocol ("JiangYun Ring" / watchfun BLEProtocolManager)

Status legend: **[APK]** = derived from decompiled LoraFit `com.wq.lorafit` (base.apk pulled from Pixel via adb,
jadx 1.5.x, see `docs/raw/`); **[LIVE]** = confirmed against a real ring (evidence/*.jsonl); **[FCC]** = FCC filing.
Anything marked only [APK] is *not yet proven on the metal*.

## 0. Identity / family

- App code path: Kotlin source `com/watchfun/bleManager/device/JiangYunRingDevice.kt` (obfuscated `defpackage/hr7`),
  protocol builder/parser `BLEProtocolManager` (`defpackage/hy7`, log tag `JY RING`). Vendor SDK namespace
  **watchfun**, family name **JiangYun (JY) ring**. [APK: docs/raw/hy7_BLEProtocolManager.java]
- LoraFit is a multi-product app: the same binary also carries Jieli RCSP (earbuds/glasses, svc AE00/AE01/AE02,
  `libjl_*.so`), a "JieTuo" ring protocol (svc 6800/6801/6802, `defpackage/vr7`) and a `com.huahen.btutil`
  earbud layer (svc DF97/DF98/DF99, adv filter FDB3/DF87). **None of those is the SR116** — the SR116 path is
  selected when the GATT table contains a service whose UUID string contains `56FF` (`defpackage/t01.checkService`).
- Chipset: **unknown**. The brief's FCC ID "2BSR6-SR116" is NOT printed on the packaging (only an FC logo — see
  ~/.tiny/ring-20260919/photos) and the FCC OET database returns "no applications on file" for grantee 2BSR6 /
  product SR116 (tools/fcc.mjs, docs/fcc/apps.fcc.gov-search.html, 2026-09-19). fccid.io / fcc.report are behind
  Cloudflare Turnstile even for headed Chrome. → chipset will come from the live GATT (DIS 0x180A strings,
  vendor services present, OTA service UUID) once ring 2 is reachable. The JY protocol itself is chip-agnostic
  (plain GATT write/notify, no RCSP framing).

## 1. Advertising [APK]

- Name `SR116-088D` (last 4 hex of MAC). Owner's ring 1 MAC **73:01:06:00:08:8D** (from LoraFit iOS).
- Manufacturer-specific AD (0xFF) as parsed by `BleVendorDataParser` (huahen layer — may or may not apply to the
  ring; verify LIVE): `cid u16le` must be **0x22EB**, `bid u16le`, `pid u16le`, `state u8` (0 = free, 1 =
  connected), `mac[6] XOR 0xAD`, `reserve[16]`; min 29 bytes. [APK: docs/raw/BleVendorDataParser.java]
- The ring does **not** advertise while connected to a phone (observed: 12 s scan, LoraFit holding ring 1).

## 2. GATT [APK]

| Role | UUID (16-bit, Bluetooth base) | Notes |
|---|---|---|
| Service | `0x56FF` → `000056ff-0000-1000-8000-00805f9b34fb` | selected by substring match "56FF" |
| Write (app → ring) | `0x33F3` | `writeChara` in `mz0.delegateConnect` |
| Notify (ring → app) | `0x33F4` | `notifyChara`; CCCD 0x2902 enable |
| Battery | `0x180F` / `0x2A19` | standard BAS, read (`hr7.getBattery`), also JY cmd 6 |
| Device Info | `0x180A` | standard DIS strings present in APK string table (2A24..2A29) — verify |

MTU: app requests MTU (`getMTU` cmd 3); packets are chunked to the negotiated MTU-3.

## 3. Frame format [APK: hy7.buildPacket / parseReceivedData]

All little-endian, **no checksum, no CRC**:

```
offset  size  field
0       2     magic   0xFCFE  → bytes FE FC on the wire (short -770)
2       2     cmd     command id (see §4)
4       2     idx     packet index (1-based); requests always 1
6       2     total   total packets in this logical message; requests always 1
8       2     len     payload length N
10      N     payload
```

Receiver rejects frames where `len(frame) != 10 + len`. Multi-packet replies (cmd 33/34/36/43/45/52) carry
`idx/total` and are reassembled by the app; `idx == total` = last chunk.
Timestamps in payloads are **6-byte LE "device time"** = local wall-clock seconds (UTC + tz offset);
convert with `utc = dev - tz_offset_seconds` (`BleCommonUtils.deviceTimestampToUtcTimestamp`).

## 4. Command matrix (request payloads) [APK: hy7]

| cmd | name (APK) | payload | reply |
|---|---|---|---|
| 1 | setTime | ts6 (device time) + 0x00 | 1: year u16, month, day, hour, min, sec |
| 2 | setUserInfo | u8 ×5 (sex, age, height, weight, ?) + u64 | ack |
| 3 | getMTU | 00 00 | ? |
| 4 | vibrateLED(mode) | u8 | ack — **find-ring candidate** |
| 6 | getBattery | 00 00 | 6: battery_percent u8, charging u8 |
| 7 | openHeartRate | – | 7 ack; live HR then streams as **cmd 11** notifications |
| 8 | closeHeartRate | – | ack |
| 9 | getSportStatus | 00 00 | ? |
| 10 | pauseOrResumeSport(u8) | u8, 0 | 10: current_sport_id u8, pause_status u8 |
| 11 | (stream) live heart rate | – | ts6, heart_rate u8 — APK self-test vector `FEFC 0B00 0100 0100 0700 29FA656900 00 5F` = 95 bpm |
| 12 | setSportTarget | u32 steps | ack |
| 13 | setAuxFunction | 13 bytes of flags | ack |
| 14 | setTimeFormat | u8 (0 = 24h) | ack |
| 15 | openCloseBpBsHrv(a,b) | u8 a, u8 b | ? (no parser branch → BP/HRV likely unsupported on SR116) |
| 19 | setBpCalibration | u16 sys, u16 dia | ack |
| 20 | openCloseTemperature | u8 | 21: ts6, temperature_raw i16 (/100 °C) |
| 23 | openCloseSpo2 | u8 | 24: ts6, spo2 u8 |
| 26 | setAppInfo | 0x00 + 12-byte app id (SimpleDeviceId from app UUID) | ack |
| 27 | (stream) multi-sport realtime | – | ts6 start, sport_type u8, ts6 now, duration u16, steps u32, calories u16, distance u16, heart_rate u8, temp i16 (/10), spo2 u8 (26 B) |
| 28 | setAppRunningInfo | u32 | ack |
| 29 | getStepInfo | – | 29: ts6, steps u32, calories u16, distance u16 |
| 30 | setAutoHeartRateSetting | start_h, start_m, end_h, end_m, enable u8, interval_min u8 (app: 0,0,23,59,on,5) | ack |
| 33 | getStepCountInfo(day) | u8 day-offset | items[16 B]: ts6, duration u16, steps u32, calories u16, distance u16 (0xFF-filled = end) |
| 34 | getSleepData(day) | u8 day-offset | items[8 B]: ts6, sleepQuality u8, moveIntensity u8 |
| 36 | getHealthRecord(day) | u8 day-offset | items[14 B]: ts6, heart_rate u8, spo2 u8, temperature_tenths i16, u32 (unused) |
| 37 | getDeviceInfo | – | firmware_version u16, mac[6], manufacturer_code u16, product_model u16 |
| 38 | controlMultiSport(u8) | u8 | 38 |
| 39 | deviceOperation(u8) | u8 | – |
| 40 | (event) button | – | button_event u8 |
| 41 | sendPaste | 01 | – (HID paste trigger for translation flow) |
| 42/43 | (event) sleep / step-history sync finished | – | ts6 |
| 45 | (event) health record sync finished | – | ts6 |
| 47 | queryAudioState | 00 00 | audio_state, ext_value |
| 48 | controlAudioMode(u8) | u8, 0 | 48/49: action, final_state |
| 49 | pauseOrResumeAudio(u8) | u8, 0 | |
| 50/51/52 | offline audio stream | – | 52 = getOfflineAudioData → Opus packets (40 B frames) via `parseAudioPacketData` |
| 53 | offline audio clear reply | – | |
| 54 | ? | – | streaming, audio_source |
| 55 | queryDeviceFeature | 00 00 | remote_recording_enabled, recording_storage_enabled, classic_bt_supported, alarm_supported (u8 each) |
| 61 | queryOfflineAudioFileCount | – | offline_file_count u16 |
| 62 | sendAppHeartbeat | – | – (sent every 2 s by the app once features are known) |
| 63 | stopOfflineRecord | – | – |
| 64 | stopOfflineRecordTransfer | – | – |
| 65 | setAlarmList | 5 × (enabled u8, hour, minute, repeatMask&0x7F) = 20 B | alarm_set_result |
| 66 | ? | – | android_connect_request / ios_connect_request / classic_bt_address |
| 67 | requestDeviceUnbind | – | unbind_result |
| 69 | queryAlarmList | – | alarms[] (4 B each) |
| — | clearOfflineAudioData(u16) | u16 | (cmd id TODO) |

## 4b. Connection sequence [APK: CardManager2.onConnected / hr7.enableNotifications]

1. GATT connect, `requestConnectionPriority(HIGH)`, read BAS 0x2A19, enable CCCD on 0x33F4 (≈100 ms delays between).
2. +1000 ms: `setTime` (1) → `setAppInfo` (26: `00` + 12-byte app id derived from the app's install UUID — identity,
   not a secret) → `openHeartRate`(7) if the user enabled live HR, else `closeHeartRate`(8) →
   `setAutoHeartRateSetting`(30) = `00 00 17 3B <enabled> <interval_min>` (window 00:00–23:59, default 5 min).
3. `queryDeviceFeature` (55); when recording is supported the app starts `sendAppHeartbeat` (62) every 2000 ms.
4. Writes are queued and paced ≥300 ms apart (150 ms during audio transfer); a write that fails 3× is dropped.
No pairing/bonding, no challenge–response was found anywhere in the JY path.

## 5. Audio ("AI recording") path [APK]

The ring records to on-board flash (`recording_storage_enabled`) as **Opus, 40-byte frames**, and streams them
over the same 33F4 notify char in cmd-52 multi-packet messages (`parseAudioPacketData`: totalPackets /
currentPacket, rate log "离线音频同步速率"). Live "remote recording" (`remote_recording_enabled`) uses cmd 48/49.
Translation itself happens in the phone (Zego / AIKIT / ChatGPT libs) — the ring is only a mic + storage.

## 6. Normalized sample contract (proposal to lane H)

`{ts, device_id, metric, value, unit, source:"sr116", raw}` with metrics: `heart_rate` bpm, `spo2` %,
`temperature` °C, `steps` count, `calories` kcal, `distance` m, `sleep_stage` (sleepQuality enum), `battery` %.

## 7. Live capture corroboration (lane DYN, Pixel HCI snoop of LoraFit ↔ ring 2, 2026-09-19)

Independent of the APK read, the on-air bytes confirm: write handle 0x0017 / notify 0x0019, `FE FC op 00 01 00 01 00
len16 payload`, ops 0x25 devinfo (MAC echoed), 0x06 battery (`63 01` = 99 %, charging), 0x01 set-time → ring echoes
Y/M/D/h/m/s, 0x3E heartbeat every ~2 s, 0x21→0x2A history, 0x07 open HR, 0x1E auto-HR, 0x08, 0x1A app-info (13 B),
0x2F, 0x3D. One op **0x44 (68)** ("name") is not in the APK's BLEProtocolManager — bytes requested from DYN.
Full dumps: `captures/` + docs/LIVE-CAPTURE.md (DYN).

## 8–9. Open items

- LIVE proof of every row above (ring 2 needed — see STATUS-R.md OWNER ASK).
- cmd 42/43/9/11 payloads; exact `vibrateLED` modes; which byte in cmd 2 is which.
- FCC 2BSR6-SR116 internal photos → chipset.
