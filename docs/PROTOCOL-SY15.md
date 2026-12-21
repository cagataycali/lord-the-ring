---
description: "The RWfit SY15-B ring: AB-framed RW SDK v2 protocol, proven live from a Mac — framing, session, commands, history."
for: "people holding an SY15-B"
---

# Second ring — RWfit SY15-B

!!! tldr "In 10 seconds"
    A Shenzhen Ruiwo ring (app RWfit) that speaks the vendor-published RW SDK v2 protocol: `AB` frames with a
    CRC-16/ARC, service `A00A`, write `B002`, notify `B003`. Proven live on fw 2.3.8: battery, steps, find, live HR
    and SpO₂, history. Drive it with `ring-cli sy15 …`; frames in `evidence/sy15.jsonl`.

??? note "Sources — the vendor SDKs this page cites"

    Status: **proven live** on the owner's SY15-B (fw 2.3.8) from a Mac mini on 2026-10-05 (evidence: `evidence/sy15.jsonl`,
    46+ frames per session). Every statement below is tagged **[live]** (seen on the ring), **[sdk]** (read in the vendor's
    published SDK, line-cited) or **[unverified]**.

    The ring is a **Shenzhen Ruiwo Intelligent Technology ("RW", app RWfit, bundle `com.rw.revivalfit`)** device. Unlike the JY ring
    (`PROTOCOL.md`), this protocol did not need an APK: the vendor publishes it.

    | ref | what | pinned |
    |---|---|---|
    | `RWFitSDK/RW_weixi_miniprogram_sdk` → `RW_SDK_DEMO/sdk/rw-ble-sdk.min.js` | the executable protocol: framing, CRC, every key, parsers, scan filter (`RW_SDK_V2.0.0_20260930`) | commit `8613daec` (PulseLoop's pin) / HEAD 2026-10-05 |
    | `RWFitSDK/RW_iOS_SDK` → `DHBleSDK.framework/Headers/DHBleCommandEnums.h` | the u16 key table with Chinese comments (`BLE_KEY_FIND_WATCH = 0x0234 //找手表命令` …) | `69b35c24` |
    | `RWFitSDK/RW_iOS_SDK/doc/blesdkios_en.md` | semantics: real-time vs continuous measuring, one measurement at a time | same |
    | `saksham2001/PulseLoopiOS` `RWfit*.swift`, `foureight84/PulseLoopAndroid` `RWfit*.kt` | independent third-party drivers, decompiled-app citations (legacy 0x7E framing too) | HEAD 2026-10-05 |

    Line numbers below (`sdk:NNNN`) refer to `js-beautify` output of `rw-ble-sdk.min.js` (2797 lines).

??? note "Radio and GATT — A00A, B002 write, B003 notify [live]"

    - Advertises `SY15-B`, service UUIDs `[A00A, 180D]`, manufacturer data **company 0x06D6** `d606 | 0200 | 8100 5246 0000 009e a680 | "CD30460003"`.
      The SDK's scan filter is exactly the mfg prefix `d6 06 02 00` + service `A00A` (`sdk:1726 mO='d6060200', mX='A00A'`) **[sdk]**;
      PulseLoop maps `d6060200` to the vendor's "T-Ring" line (pidType 4). The ASCII tail is the serial (fw reply repeats `30460003`). The 0x8100…
      body is **[unverified]**. 180D is advertised but **no Heart Rate Service exists in the GATT** — do not rely on it.
    - GATT: only vendor services. **A00A: B002 write/wwr/notify, B003 read/notify** = the data channel (`sdk:2608`). FF00 (FF01/02/03) =
      PixArt OTA service (framing hint only, PulseLoop `RWfitUUIDs.pixartOTA`); 0BC0 (0BC1/0BC2) unused by the SDK **[unverified purpose]**.
      MTU 185. Write B002 **without response**; subscribe B003.
    - **macOS bonds the ring as a HID "Mouse" and keeps it connected** (same as the JY, `PROTOCOL.md §7d`). `CBCentralManager
      retrieveConnectedPeripheralsWithServices([A00A])` returns it instantly; we attach there and never need the phone to let go. **[live]**
      (The ring still holds one *data* session: RWfit on the iPhone and this driver should not both be initialised at once — untested.)

??? note "Framing — AB flag len crc, CRC-16/ARC [live][sdk]"

    ```
    AB  flag  lenHi lenLo  crcHi crcLo  | keyHi keyLo keyFlag | data…
                                         \_____________ payload (len bytes, ≥3) _____________/
    crc = CRC-16/ARC(payload)   poly 0xA001 reflected, init 0x0000, no xorout, big-endian on the wire   (sdk:480 table, sdk:482 Vh)
    ```

    | flag | meaning | who | ack? |
    |---|---|---|---|
    | `01` | request | both | the receiver answers with an `11` frame of the same key. **For every `01` frame the DEVICE sends, the app writes back an empty `11` echo** (`AB 11 00 03 crc key keyFlag`, `sdk:716`) |
    | `11` | ack / reply (may carry data) | both | never acked |
    | `21` | unsolicited push (battery, live values, touch…) | device | never acked (`sdk:709`) |

    keyFlag: `00` set · `10` get · `20` session/bind variant · `30` delete (history consume) (`sdk:289-292 Fl/Ff/Fg/FJ`).
    Reassembly: scan for `AB`, need ≥4 bytes for the length, drop a byte and resync on bad length (`<3` or `>0x2000`) or bad CRC (`sdk:526 class Vb`).
    Command gate: one in flight, 5 s timeout, 2 retries (`sdk:738 CMD_TIMEOUT_MS=0x1388, MAX_RETRY=2`).

??? note "Session — the vendor initialize() sequence [live]"

    Vendor `initialize()` (`sdk:1805`), reproduced byte-for-byte and acked by the ring:

    | step | frame sent | reply |
    |---|---|---|
    | session | `AB 01 0007 e572 0302 20 00000001` | `11 0302/20 [00]` |
    | timezone | `AB 01 0005 crc 0202 00 [int8 quarter-hours east of UTC][platform]` platform 1 = iOS, 2 = other (`sdk:323 FZ`) — EDT sent `f0 02` | `11 0202/00` |
    | set time | `AB 01 0009 crc 0201 00 [yy-2000 mm dd hh mm ss]` **local wall-clock** (`sdk:597 Vc`) | `11 0201/00` |
    | function menu | `0263/10` | 100-byte bitmap (§4) |
    | password (only if menu says so) | `0304/00 "0000"` ASCII (`sdk:294 FI`) | not needed on this ring |

    Without the session frame the ring still answers reads (not re-tested); the SDK always sends it first.

??? note "Function menu 0263 — the feature bitmap [live]"

    Reply data (100 bytes) on fw 2.3.8:
    `00 01 01 00 00 00 01 01 01 01 01 01 01 01 00 00 01 e6 c8 00 00 00 01 00 00 00 01 00 00 03 00 01 00…00 01 01 01 00 01 01 01 01 01 00…`
    Decoded with the SDK's offsets (`sdk:773 VN`; payload offset − 3 = data offset, bit n):
    findDevice ✓ · supportMotoVibrationLevel ✓ · **supportVibrationControl ✗** · healthDataSwitch ✓ → step ✓ hr ✓ sleep ✓ workout ✓ bloodOxy ✓ hrv ✓ pressure(stress) ✓ ·
    bloodPress ✗ bloodSugar ✗ temperature ✗ · msgNotification ✓ takePhoto ✓ alarm ✓ recovery ✓ powerOff ✓ setBtName ✓ · passwordAuth ✗ · activityDataInterval 60 min.
    `ring-cli sy15 info` prints the full map.

??? note "Commands proven on the ring [live]"

    | key | keyFlag | data → | reply data | decoded |
    |---|---|---|---|---|
    | `0203` power | 10 | — | `24 10 11` / `27 0f 22` | level %, voltage mV u16, [charging u8 when present] (`sdk:742 VO`) — 36 % 4113 mV, later 39 % 3874 mV |
    | `0204` firmware | 10 | — | `02 03 08 00 30 00 40 00 "30460003"` | **2.3.8**, then screen w/h LE? **[unverified]**, then serial ASCII |
    | `020B` vibration level/count | 10 / 00 | `[level 1..3, count]` | `03 03` | `BLE_KEY_VIBRATION`; set `03 03` acked |
    | **`0234` find device** | 00 | `01` | empty `11` | **the ring buzzes** — owner confirmed twice (5 sends). This is the vibrate path on this firmware. |
    | `0613` vibration control | 00 | `[mode 1..15/255, strength 0..3, groups, freq, pause]` (`sdk:399 V3`) | **no reply** | protocol 2.3.3 feature; menu bit off on fw 2.3.8 → unsupported |
    | `051A` today steps | 10 | — | `[ts u32][?][steps u24][cal×10 u32][dist×10000 u32]` + 16-byte hourly rows | 0 steps / 9 hourly rows on a fresh ring (`sdk:VJ`) |
    | `0609` measure control | 00 | `[type, 05, 01/00]` type 03 HR · 09 SpO2 · 08 temp · 0A HRV · 0D stress · 04 BP · 10 glucose (`sdk:411 V5`) | `11` ack, then **device `01 0609/00 [type 05 status]`** | status 0 = completed (`sdk:1490 md`). **Not worn → status 0 arrives immediately with no samples.** |
    | `0224` live HR | — | device `01` frames | 6-byte rows `[ts u32, bpm, 00]` | worn: **16 samples 83→92 bpm in ~30 s**, then 0609 status 0 |
    | `024E` live SpO2 | — | same | `[ts, %, 00]` | **98, 97 %** then completed |
    | `0503` HR history | 10 (… 30) | — | pages of 6-byte rows; empty data = end | returned the manual reading (90 bpm) |
    | `0509` SpO2 history | 10 | — | same | 97 % |
    | `0502`/`0505`/`050A`/`050D` steps/sleep/HRV/stress history | 10 | — | empty on this fresh ring | — |

    Timestamps everywhere: **u32 big-endian seconds since 2000-01-01 in LOCAL time** → unix = `v + 946684800 − utcoffset` (`sdk:VM`, `Vv=0x386d4380`).

    History strategy (`sdk:2228 performHealthSync`): `GET key/10` repeatedly, each reply is one page, an **empty** reply ends the stream; then
    `key/30` DELETE consumes it on the ring (sleep: delete after *every* page). `ring-cli sy15 sync` is read-only unless `--delete`
    (deleting makes the data invisible to RWfit). Without delete the ring re-serves the same first page — the driver stops on a repeat.

    Pushes seen so far: none (`21` frames). The SDK decodes `21` pushes of 0203 battery, 02xx live values, 0406 touch `[keyType, touchType]`,
    0601 camera, 0604 workout state, 027B health alert (`sdk:1451-1516 md`) **[sdk]**.

??? note "Keys not yet exercised [sdk]"

    `0202` tz · `0205` user profile · `0206` goal · `0208` sedentary · `0209` DND · `020A` raise-to-wake · `020C` units · `0210` alarms (`30 ff` delete all) ·
    `0211` language · `0216` HR auto interval (30/60 min only, doc §3.2.2.2) · `0221` drink reminder · `0225` SpO2 auto · `022x`… · `0242` BT name · `0263` menu ·
    `0268` wear hand · `026A` HRV auto · `026B` stress auto · `027F` · `0282/0283` alarm vibration duration / interval · `0302` session · `0304` password ·
    `0305` password reset · `0406` touch push · `0601` camera · `0604` workout · `0612` app foreground/background (`1` fg `2` bg — "needed for live steps") ·
    `0801–080A` record (voice-memo style file list/transfer) · `0A0A` factory test. Legacy `0x7E` framing (XOR checksum, 0xFE/0xFF acks) exists in the
    app for older "Realtek" rings — not this one (no `AE00`, has `FF00` ⇒ modern framing, PulseLoop `r5/b.java:700-727`).

??? note "Driver — ring-cli sy15"

    `ring/sy15_codec.py` (pure; 26 tests on captured frames in `tests/test_sy15_codec.py`), `ring/sy15.py` (bleak transport + typer sub-app).

    ```
    ring-cli sy15 scan | init | info | battery | steps | settime | find [--level 1..3] | vibrate (0613) |
                  hr|spo2|hrv|stress|temp [--seconds] | sync [--kinds steps,hr,spo2,sleep,hrv,stress] [--delete] | raw KEY [KF] [HEX] | listen
    ```
    All commands attach to the macOS-held peripheral first, else scan for `SY15*` / company 0x06D6 / service A00A. Evidence → `evidence/sy15.jsonl`.

??? note "Open questions"

    - `0609` status codes other than 0 (SDK shows `status = raw + 10`, meanings undocumented).
    - Whether find-device vibration strength follows `020B` level (set 3/3 → owner felt it; not A/B-tested).
    - Battery voltage jump 4113 → 3874 mV between reads 10 min apart (charger contact?) — watch the optional charging byte.
    - `0612 [01]` foreground hint may enable live step pushes (`21 024D`) — untested.
    - 0BC0/0BC1/0BC2 service purpose; the `8100 5246 0000 009e a680` adv body (`9e a6` appears in the BT address `46:00:00:00:9E:A6`).
