---
description: "How the protocol was recovered in a day: the APK, an HCI snoop of the vendor app, and a Python client — a reproducible recipe."
---

# Reverse engineering

No datasheet, no SDK, no FCC filing. Everything on this site came from three
sources that had to agree, and the whole thing took one day with four agents
working in parallel lanes. Here is the recipe, so it can be repeated for the
next ring.

## 1. The vendor app (static)

```sh
adb shell pm path com.wq.lorafit                     # base.apk + splits → apk/paths.txt
adb pull /data/app/…/base.apk apk/
jadx --output-dir apk/jadx apk/base.apk              # jadx 1.5.x; a huge method may need
jadx --single-class hy7 --decompilation-mode fallback apk/base.apk   # …the fallback mode
```

LoraFit is R8-obfuscated; the useful classes were found by string: the log tag
`JY RING` leads to `BLEProtocolManager` (`defpackage/hy7` — every request
builder and the reply parser), and `JiangYunRingDevice` (`defpackage/hr7` —
what the app does with each reply). `CardManager2` picks this path when a
service UUID contains `56FF`. Excerpts that matter are kept in `docs/raw/`.

From the APK alone: the frame header, ~40 command ids, payload layouts, the
connect sequence, write pacing, the audio codec parameters, and the fact
that there is no authentication. What the APK cannot tell you: field order in
the header (both orders compile), which commands this hardware actually
answers, and anything the firmware pushes that the app ignores.

## 2. The vendor app (dynamic)

Let LoraFit talk to the ring on a Pixel with the **Bluetooth HCI snoop log
socket** on, drive every screen, mark every tap, and decode the ATT layer:
[Live capture](protocol/live-capture.md), `tools/capture.sh`,
`tools/btsnoop_att.py`. This fixed the header order, proved the connect burst,
showed `0x19` (SpO₂ ended without value) and `0x44` (name) which the APK
parser does not know, and showed which screens never touch the ring.

## 3. A client of our own

`bleak` on a Mac, one command at a time, every frame into `evidence/*.jsonl`:

```sh
ring-cli gatt            # the whole table — that is where the Dialog SUOTA service (chip id) came from
ring-cli raw 37          # ask, look, write it down
ring-cli listen 60       # what does the ring say on its own?
```

Rules that kept it honest: a claim is **[LIVE]** only with a JSONL line;
settings acks are echoes, so compare bytes; never send `deviceOperation`,
unbind or anything on `FEF5`.

## Things that bit us

- **macOS bonds the ring as a Mouse** within minutes and hides it from every
  other scanner — hours were lost to "the ring vanished" before
  `system_profiler SPBluetoothDataType` showed it under *Connected*.
  [macOS transport](protocol/macos.md).
- **Android re-enables Bluetooth by itself** a few minutes after
  `svc bluetooth disable`, and a stack restart kills the snoop socket.
- **The cradle is a body.** HR 80–103 and 31 °C in the charger looked like a
  person for a while.
- **The headerless 13-byte frame** after device info looked like corruption; it
  is the advertising manufacturer data replayed on the link.
- **Header field order** was wrong in the first draft; only the 1522-packet
  audio stream could prove `total` comes before `index`.
- **Duration ≠ speech.** A 6-minute memo file held 30 seconds of talking; a
  local Whisper run called it silence.
- **The FCC id on listings has no filing.** Chip identity came from the GATT
  table (`FEF5` SUOTA = Dialog DA14xxx), not paperwork.

## Ethics and scope

Interoperability, on rings we bought, so their owner can read their own data.
Nothing here bypasses a protection — there is none to bypass — and the
destructive operations the firmware exposes are documented so that nobody
sends them by accident. If you find a ring that speaks this protocol under
another brand, add its name to the [FAQ](faq.md).
