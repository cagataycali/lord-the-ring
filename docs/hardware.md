---
description: "What is inside the SR116 / JY-Y3 ring: HR3918 sensor, Dialog radio, battery, charger, LEDs, and the 4-tap gesture."
---

# Hardware

<figure markdown>
![The box: SMART RING · AI Recording Ring / AI Translation Ring](assets/box-art.jpg){ width="420" }
<figcaption>The box. Two finishes — the same firmware inside.</figcaption>
</figure>

The ring is sold under many brand names with the same specification panel on
the back of the box. What it says, and what we measured:

| | box | measured |
|---|---|---|
| Heart-rate sensor | **HR3918** | optical PPG: green + red LEDs and a photodiode in one window on the inside of the band — HR, SpO₂ (red/IR ratio) and skin temperature come from here |
| Storage | 128 KB ROM + 96 KB RAM | that is the MCU. Memos live in a separate flash: a single 6-minute memo pulled off the ring was ≈ 730 KB of Opus, so it is at least that large. Pull memos promptly anyway |
| Battery | polymer, capacity not stated | runtime not yet measured. Level via cmd 6 — the BLE Battery Service reads 100 % regardless |
| Charging | magnetic cradle | `charging = 1` in cmd 6; the ring keeps sensing in the cradle (HR 80–103 bpm, 31 °C — the cradle, not you) |
| Working temperature | 0–50 °C | |
| Compatibility | Android 5+, iOS 10+, LoraFit | any BLE central — the protocol has no pairing |
| Radio | — | **Dialog / Renesas DA14xxx** (SUOTA service `FEF5` present); BLE 5, MTU 512; advertises HID `0x1812` and a vendor id of `0x594A` ("JY") |
| Firmware | V152 (LoraFit device page) | `0x0098` in device info and in the advertising data |
| Names | | `SR116-088D`, `JY-Y3-011A` — model + last four hex digits of the MAC, a per-unit label |

## Gestures and feedback

| you do | the ring | on the wire |
|---|---|---|
| **tap 4×** quickly | vibrates once, starts a **voice memo** to flash | state `0x10` in cmd 0x2F; file count +1 when done |
| tap 4× again | vibrates, stops | `0x3D` count; `0x36 <n>` after a pull |
| single press (button) | — | cmd 40 event `01`; release `02 → 00` |
| `ring-cli find` | vibrates | cmd 4 echo `01` |
| set on the cradle | charging | cmd 6 `charging = 1`, pushed every ~30 s |

The optical window lights up during a measurement (green for heart rate;
red/infrared for SpO₂, as PPG sensors of this class do). It is the only
visible indicator; there is no screen.

## Wearing it

Sensor window on the **palm side** of the finger, snug enough that it does not
rotate. No ticks in 30 seconds of `ring-cli hr` means the sensor does not see
skin — the ring never says so itself.

## What is not there

- No screen, no speaker: feedback is vibration and the LEDs.
- No time zone: the clock is local seconds set by whoever connects
  ([Time](protocol/time.md)).
- No authentication: anyone in range can do everything on this site
  ([Security](https://github.com/cagataycali/lord-the-ring/blob/main/SECURITY.md)).
- No FCC filing found for the "2BSR6-SR116" id some listings quote; the box
  carries only the FC mark. Chip identification came from the GATT table, not
  from paperwork ([Reverse engineering](reverse-engineering.md)).

<figure markdown>
![Specification panel on the back of the box](assets/box-specs.jpg){ width="360" }
<figcaption>The specification panel, as printed.</figcaption>
</figure>
