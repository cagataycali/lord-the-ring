---
description: "Every JY ring command id with its request payload, reply shape and proof status."
---

# Command reference

`cmd` is the u16 at offset 2 of the [frame](framing.md). Decimal first, hex in
parentheses where captures usually show it. `ts6` = 6-byte local-time seconds
([Time](time.md)). Status: ✅ **[LIVE]** · 📡 **[CAPTURE]** · 📖 **[APK]** only · ⛔ never send.

## Link, identity, time

| cmd | name (APK) | request payload | reply | status |
|---|---|---|---|---|
| 1 | setTime | `ts6 + 00` | echo: `year u16, month, day, hour, min, sec` | ✅ |
| 3 | getMTU | `00 00` | — (MTU is negotiated at ATT level; 512) | 📖 |
| 26 (0x1A) | setAppInfo | `00 + app_id[12]` | echo | ✅ |
| 28 | setAppRunningInfo | `u32` | ack | 📖 |
| 37 (0x25) | getDeviceInfo | — (also pushed on connect) | `firmware u16, mac[6], manufacturer u16, model u16` | ✅ |
| 55 (0x37) | queryDeviceFeature | `00 00` | `remote_recording, storage` u8 each (APK also lists `classic_bt`, `alarm_supported`; both rings answer 2 bytes) | ✅ |
| 62 (0x3E) | sendAppHeartbeat | — | — · every 2 s while connected | ✅ |
| 66 | (connect request) | — | `android/ios_connect_request`, `classic_bt_address` | 📖 |
| 68 (0x44) | *(push)* device name | — | `len u8, ASCII` — not in the APK parser | ✅ |
| 67 | requestDeviceUnbind | — | `unbind_result` | ⛔ |
| 39 (0x27) | deviceOperation | `u8`: 0 reboot · 2 factory reset | — | ⛔ |

## Battery, find, settings

| cmd | name | request | reply | status |
|---|---|---|---|---|
| 6 | getBattery | `00 00` (also pushed) | `percent u8, charging u8` | ✅ |
| 4 | vibrateLED | `mode u8` | echo `01` | ✅ (buzz felt) |
| 2 | setUserInfo | `u8×5 (sex, age, height, weight, ?) + u64` | ack | 📖 |
| 12 | setSportTarget | `steps u32` | ack | 📖 |
| 13 | setAuxFunction | 13 flag bytes | ack | 📖 |
| 14 | setTimeFormat | `u8` (0 = 24 h) | ack | 📖 |
| 30 (0x1E) | setAutoHeartRateSetting | `start_h, start_m, end_h, end_m, enable, interval_min` | echo | ✅ |
| 65 (0x41) | setAlarmList | 5 × `enabled, hour, minute, repeat&0x7F` = 20 B | `alarm_set_result` | 📖 |
| 69 (0x45) | queryAlarmList | — | `alarms[]` 4 B each (both rings: empty) | ✅ |

## Vitals — live

| cmd | name | request | reply | status |
|---|---|---|---|---|
| 7 | openHeartRate | — | ack; ticks follow as cmd 11 | ✅ |
| 8 | closeHeartRate | — | echo | ✅ |
| 11 (0x0B) | *(stream)* live HR | — | `ts6, hr u8` every ~5 s | ✅ |
| 17 (0x11) | *(push)* HR session ended | — | empty | ✅ |
| 23 (0x17) | openCloseSpo2 | `u8` | toggles; then 24 | 📡 |
| 24 (0x18) | *(stream)* SpO₂ | — | `ts6, spo2 u8` | 📡 |
| 25 (0x19) | *(push)* SpO₂ ended without value | — | empty (`setBloodStatus(false)`) | 📡 |
| 20 (0x14) | openCloseTemperature | `u8` | then 21 | 📖 |
| 21 (0x15) | *(stream)* temperature | — | `ts6, raw i16` (/100 °C) | 📖 |
| 15 / 19 | BP · HRV · BP calibration | | no parser branch → *not supported on this ring* | 📖 |

## Activity, sleep, history

| cmd | name | request | reply | status |
|---|---|---|---|---|
| 29 (0x1D) | getStepInfo | — (also pushed) | `ts6, steps u32, kcal u16, distance u16` | ✅ |
| 33 (0x21) | getStepCountInfo | `day u8` (0 = today) | items 16 B: `ts6, duration u16, steps u32, kcal u16, distance u16`; `FF`-filled = end | ✅ |
| 34 (0x22) | getSleepData | `day u8` | items 8 B: `ts6, quality u8, motion u8` — 300 s buckets | ✅ |
| 36 (0x24) | getHealthRecord | `day u8` | items 14 B: `ts6, hr u8, spo2 u8, temp_tenths i16, u32 unused` | ✅ |
| 42 (0x2A) | *(terminator)* steps done | — | `ts6` = day 00:00 | ✅ |
| 43 (0x2B) | *(terminator)* sleep done | — | `ts6` | ✅ |
| 45 (0x2D) | *(terminator)* records done | — | `ts6` | ✅ |
| 38 (0x26) | controlMultiSport | `u8` | 38 | 📡 |
| 10 | pauseOrResumeSport | `u8, 00` | `sport_id u8, paused u8` | 📡 |
| 27 (0x1B) | *(stream)* sport realtime | — | 26 B: start ts6, type, now ts6, duration u16, steps u32, kcal u16, dist u16, hr u8, temp i16, spo2 u8 | 📡 |
| 9 | getSportStatus | `00 00` | ? | 📖 |
| 40 (0x28) | *(event)* button | — | `u8`: 1 press · 2 → 0 release | ✅ |

## Audio

Details and the packet layout are in [Audio](audio.md).

| cmd | name | request | reply | status |
|---|---|---|---|---|
| 47 (0x2F) | queryAudioState | `00 00` | `state u8, ext u8` — `0x00` idle · `0x10` recording · `0x40` recording to flash | ✅ |
| 48 (0x30) | controlAudioMode | `mode u8, 00` — 0 stop · 1 online record · 2 AI dialog | `action, final_state` | ✅ |
| 49 (0x31) | pauseOrResumeAudio | `u8, 00` | | 📖 |
| 50 / 51 (0x32/0x33) | *(stream)* live audio packets | — | `u32 seq, u16 0, 12 × 40 B Opus` | 📖 |
| 52 (0x34) | getOfflineAudioData / *(stream)* memo packets | — | same layout, `total/index` = packets | ✅ |
| 54 (0x36) | clearOfflineAudioData | `remaining u16` (echo what the ring pushed) | ring pushes `0x36 <remaining>` after the last packet | ✅ |
| 61 (0x3D) | queryOfflineAudioFileCount | — | `count u16` | ✅ |
| 63 (0x3F) | stopOfflineRecord | — | — | 📖 |
| 64 (0x40) | stopOfflineRecordTransfer | — | — · sent 1 s before 0x34 | ✅ |
| 41 (0x29) | sendPaste | `01` | HID paste trigger for the translation flow | 📖 |
