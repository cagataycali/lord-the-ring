---
description: "From a boxed ring to your first heart-rate reading and your first voice memo, in the order you will actually do it."
---

# Getting started

Ten minutes: install the driver, find the ring, read its battery, take a
heart-rate reading, pull a memo. A phone is **not** required — but if the ring
is currently paired to one (LoraFit or the tiny app), it will not answer a
computer until that link is dropped. One central at a time.

## 0. What you need

- A ring from the SR116 / JY-Y3 family (the box says *SMART RING · AI
  Recording Ring / AI Translation Ring · Heart Rate sensor HR3918 · Compatible
  software: LoraFit*). Charge it first — the magnetic cradle, an hour.
- A computer with Bluetooth LE: macOS 14+ or Linux with BlueZ. Python 3.11+.
- Optional: `ffmpeg` for `.wav` conversion of memos.

## 1. Install

```sh
git clone https://github.com/cagataycali/lord-the-ring && cd lord-the-ring
python3 -m venv .venv && . .venv/bin/activate
pip install -e .            # bleak, typer, rich
ring-cli --help
```

Or straight from GitHub without cloning: `pip install git+https://github.com/cagataycali/lord-the-ring`.

## 2. Find the ring

Take it **off the charger** if you want vitals, and make sure no phone holds it
(LoraFit: disconnect; tiny app: toggle the ring off in Devices).

```sh
ring-cli scan --seconds 15
```

```json
[{"address": "244FA1B5-…", "name": "JY-Y3-011A", "rssi": -58,
  "mfr": {"mac": "73:01:06:00:01:1A", "firmware": 152}}]
```

Empty list? The ring is either connected elsewhere, or you disconnected from
it less than ~40 s ago — it stays quiet for a while. Wait and scan again.

!!! warning "macOS will adopt the ring"
    Within minutes of a session, macOS bonds the ring as a *Mouse* and keeps
    it connected — great for the Mac (`ring-cli` then attaches in 10 ms), bad
    for your phone (it can no longer see the ring). Hand it back with
    *System Settings → Bluetooth → ⓘ → Forget This Device*.
    [Why](protocol/macos.md).

## 3. Talk to it

```sh
export RING=244FA1B5-…                    # or the MAC on Linux
ring-cli info -a $RING                    # firmware, MAC, features, battery
ring-cli battery -a $RING                 # {"battery_percent": 100, "charging": 0}
ring-cli find -a $RING                    # it vibrates
ring-cli handshake -a $RING               # set the clock, app identity, auto-HR every 5 min
```

Every command appends the frames it sent and received to `evidence/raw.jsonl`
(`-e` to change) — hex plus decoded values, so a surprising answer is never
lost.

## 4. Vitals

Put the ring on a finger, sensor on the palm side, snug.

```sh
ring-cli hr --seconds 30 -a $RING         # one tick every ~5 s → [{"ts": …, "hr": 85}, …]
ring-cli steps -a $RING                   # today's snapshot
ring-cli sync --days 2 -a $RING           # step buckets, sleep buckets, HR/SpO₂/temp records
```

`hr` returning `[]` means the ring did not see a finger — there is no error
frame in this protocol. On the charger you will get *cradle* readings (HR
80–103, 31 °C); ignore them.

## 5. A voice memo

Tap the ring **four times** quickly; it vibrates and starts recording. Talk.
Four taps again to stop (or wait; it stops on its own).

```sh
ring-cli audio-state -a $RING             # {"state": 0, "files": 1}
ring-cli audio-pull -a $RING              # → captures/memo.opus (+ memo.wav if ffmpeg) and deletes it from the ring
```

`--no-clear` keeps the file on the ring. `ring-cli audio-record --seconds 10`
streams the mic live instead (worn, not on the charger).

## 6. Into tiny

If this machine is enrolled on a tiny.technology account (`npx tiny-tech`
puts `{deviceId, token}` in `~/.tiny/device.json`):

```sh
ring-cli audio-post captures/memo.opus    # → inbox item "ring_memo", transcribed
ring-cli bridge -a $RING --days 2         # stay connected, post vitals every 60 s
```

Or skip the computer entirely: the tiny iOS/Android app is a ring gateway on
its own — [Phone gateway](tiny/gateway.md). Either way the data shows up at
`tiny.technology/health` and your agent can answer *"how did I sleep?"*.

## Next

- [Hardware](hardware.md) — what is inside and what the taps and LEDs mean
- [Protocol](protocol/index.md) — every byte, with its proof
- [CLI reference](driver/cli.md) — all 21 commands
