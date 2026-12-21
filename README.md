<h1 align="center">lord-the-ring</h1>

<p align="center"><b>A $30 AI smart ring, freed. tiny is the app.</b><br>
<sub>Reverse-engineered BLE protocol + Python driver for the SR116 / JY-Y3 (LoraFit) rings</sub></p>

<p align="center">
  <a href="https://cagataycali.github.io/lord-the-ring/getting-started/">Get started</a> ·
  <a href="https://cagataycali.github.io/lord-the-ring/protocol/">Protocol</a> ·
  <a href="https://cagataycali.github.io/lord-the-ring/driver/cli/">CLI</a> ·
  <a href="https://cagataycali.github.io/lord-the-ring/tiny/">tiny</a> ·
  <a href="https://cagataycali.github.io/lord-the-ring/">Docs</a>
</p>

<p align="center">
  <a href="https://github.com/cagataycali/lord-the-ring/actions/workflows/ci.yml"><img alt="ci" src="https://github.com/cagataycali/lord-the-ring/actions/workflows/ci.yml/badge.svg"></a>
  <a href="https://github.com/cagataycali/lord-the-ring/actions/workflows/docs.yml"><img alt="docs" src="https://github.com/cagataycali/lord-the-ring/actions/workflows/docs.yml/badge.svg"></a>
  <img alt="python 3.11+" src="https://img.shields.io/badge/python-3.11%2B-3776ab">
  <img alt="license Apache-2.0" src="https://img.shields.io/badge/license-Apache--2.0-0e8fa8">
</p>

<p align="center"><img src="docs/assets/ring-trio.webp" width="560" alt="The SR116 / JY-Y3 smart ring in black, silver and gold"></p>

The ring is a "SMART RING · AI Recording Ring / AI Translation Ring" sold under
a dozen names for about $30: an HR3918 optical sensor, a microphone, 128 KB of
flash for voice memos, a Dialog DA14xxx radio and a phone app called LoraFit
that sends your recordings to somebody's cloud. This repository is the
protocol it speaks, written down and proven byte-for-byte, and a driver that
turns the ring into a health device on your own
[tiny.technology](https://tiny.technology) account. Vitals go to your agent;
memos land in your inbox, transcribed; the vendor app is no longer needed.

**Vitals** — HR every 5 s, SpO₂, skin temperature, steps, sleep into `/health` on your account.
**Memos** — tap the ring four times and talk; tiny transcribes it and answers (proven: question spoken into the ring → push reply in 28 s).
**Voice & agent** — your agent reaches the ring (find · battery · measure HR/SpO₂ · record · memo pull) through the phone queue.
When the ring goes quiet: [Troubleshooting](https://cagataycali.github.io/lord-the-ring/troubleshooting/) · the words this project uses: [Glossary](https://cagataycali.github.io/lord-the-ring/glossary/).

## What it does

| | status | how |
|---|---|---|
| **Battery + charging** | ✅ | cmd 6 (the standard Battery Service lies) |
| **Heart rate**, live | ✅ | cmd 7 open → cmd 11 ticks every 5 s → cmd 17 end |
| **SpO₂, skin temperature** | ✅ | health records (cmd 36); live SpO₂ via 23/24 |
| **Steps · kcal · distance** | ✅ | snapshot (29) + day history (33) |
| **Sleep** buckets | ✅ | cmd 34, 300 s buckets, cradle-aware |
| **Voice memos** (4-tap on the ring) | ✅ | 0x3D count → 0x40 → 0x34 Opus stream → `.opus`/`.wav` → 0x36 delete |
| **Live audio** from the ring mic | ✅ | 0x30 mode → 0x32/0x33 frames, 16 kHz mono Opus |
| **Find (vibrate)**, set time, auto-HR schedule | ✅ | cmds 4 · 1 · 30 |
| **Button / gesture events** | ✅ | cmd 40 |
| **Wear detection** | ⚠️ | inferred: no HR ticks in 30 s = off the finger |
| **Alarms** | 📄 | cmd 69/65 exist; both rings report `alarm_supported` absent |
| **OTA · factory reset · unbind** | ⛔ | documented, deliberately never implemented |

Everything marked ✅ was measured on a real ring with the bytes kept in
[`evidence/`](evidence/) — not read off a datasheet.

## Quick start

```sh
python3 -m venv .venv && . .venv/bin/activate
pip install -e .                 # bleak, typer, rich
brew install ffmpeg              # optional: a .wav next to every .opus memo

ring-cli scan                    # who is advertising (a ring held by a phone does NOT show up)
ring-cli battery -a <uuid|mac>   # {"battery_percent": 100, "charging": 1}
ring-cli hr --seconds 30         # live heart rate (0 samples = not on a finger)
ring-cli sync --days 2           # steps / sleep / HR·SpO₂·temp history
ring-cli audio-pull              # memos on the ring → captures/memo.opus (+ .wav), then clear
```

`-a` takes a CoreBluetooth UUID on macOS or the ring's MAC on Linux. Without
it the CLI connects to the first ring it sees — pass the address when two are
in the room. Full walk-through: [Getting started](https://cagataycali.github.io/lord-the-ring/getting-started/).

## How it fits together

```mermaid
flowchart LR
  R((ring<br/>SR116 · JY-Y3)) -- "BLE 56FF<br/>FE FC frames" --> G
  subgraph G[gateway — one of]
    P[tiny iOS / Android app<br/>RingGateway]
    M[ring-cli bridge<br/>on a Mac / Pi]
  end
  G -- "POST /api/health/ingest<br/>POST /api/health/media" --> W[tiny worker<br/>health · media · inbox]
  W --> A[your agent<br/>health_summary · health_query]
  W --> U[tiny.technology/health<br/>iOS · Android · web]
```

The ring holds one BLE central. In daily use that is the tiny app on your
phone; the Python driver is the reference implementation, the capture toolkit,
and a bridge for a desk machine. Both post the same
[sample contract](https://cagataycali.github.io/lord-the-ring/tiny/health/).

## The protocol, in one screen

```
FE FC | cmd u16 | total u16 | index u16 | len u16 | payload        (LE, no checksum, no auth)
service 000056FF · write 000033F3 · notify 000033F4 · MTU 512 · timestamps = LOCAL seconds
```

Connect burst: 37 device-info → 68 name → 55 features → 29 steps → 6 battery.
Writes are paced ≥300 ms; a heartbeat (0x3E) every 2 s keeps audio alive;
history replies end with 42/43/45 carrying that day's midnight. Memo packets
carry `u32 ring-seconds · u16 0 · 12 × 40 B Opus` and are never glued.
Full reference with sources for every claim:
**[Protocol](https://cagataycali.github.io/lord-the-ring/protocol/)**.

## Compatibility

| | |
|---|---|
| Rings | SR116 family (`SR116-xxxx`) and `JY-Y3-xxxx` — the LoraFit "JiangYun" path. Same firmware, same protocol; the name is a per-unit label |
| Radio | Dialog / Renesas DA14xxx (SUOTA `FEF5` present — never written) |
| Sensor | HR3918 optical HR/SpO₂; skin temperature; 3-axis motion for steps/sleep/gestures |
| Vendor app | LoraFit (Android `com.wq.lorafit`, iOS) — used only as the source of truth for the protocol |
| Hosts | macOS 14+ (CoreBluetooth), Linux (BlueZ) via bleak; Python 3.11+ |
| Not covered | LoraFit's second family (Jieli RCSP, "JieTuo" rings) — different chip, different protocol |

## Second family: RWfit SY15-B

The `SY15-B` (Shenzhen Ruiwo, app RWfit) speaks the vendor-published RW SDK v2 protocol (`AB` frames, CRC-16/ARC) — [Second ring](https://cagataycali.github.io/lord-the-ring/PROTOCOL-SY15/).
`ring-cli sy15 battery|steps|find|hr|spo2|sync …` drives it from the Mac; macOS keeps it connected so the phone never has to let go.

## Repository

```
ring/        driver — transport · codec · commands · audio · export · bridge · cli · sy15 (second family)
tests/       codec/export unit tests (no ring needed)
docs/        the site (mkdocs-material); docs/protocol is the contract, docs/dev the lane history
tools/       Pixel HCI-snoop capture, btsnoop → ATT JSONL, scanner, launchd installer
evidence/    JSONL proof for every ✅ above     captures/  vendor-app snoops, GATT dump
tiny/        use_ring.mjs — the local agent tool
```

[AGENTS.md](AGENTS.md) is the map (and the radio etiquette); [CONTRIBUTING.md](CONTRIBUTING.md)
has the workflow; [SECURITY.md](SECURITY.md) explains what an unauthenticated ring means.

## Safety and legal

This is interoperability research on hardware we own, so its owner can read
their own data. The ring has **no authentication** — anyone in range can do
what this driver does — so the driver ships no reboot, factory-reset, unbind or
OTA verb, and you should only point it at a ring you own. Not affiliated with
HUADU, LoraFit or Dialog. Apache-2.0 ([LICENSE](LICENSE)).

---

<p align="center"><sub>
A body in the <b>tiny</b> family:
<a href="https://github.com/cagataycali/sticky-the-reterminal">sticky-the-reterminal</a> ·
<a href="https://github.com/cagataycali/fomo-the-arm">fomo-the-arm</a> ·
<a href="https://github.com/cagataycali/scout-the-rover">scout-the-rover</a> ·
<a href="https://github.com/cagataycali/q-the-brain">q-the-brain</a> ·
<a href="https://github.com/cagataycali/raspberry-the-pi">raspberry-the-pi</a> ·
<b>lord-the-ring</b>
</sub></p>
