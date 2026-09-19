# lord-the-ring

Reverse-engineered protocol + Python driver for the **SR116-088D** BLE smart ring
(HUADU, FCC 2BSR6-SR116, HR3918 optical sensor, companion app **LoraFit** — Android `com.wq.lorafit`,
iOS id6762742665). Ring 2 in the owner's fleet advertises as `JY-Y3-011A` (same firmware family, same protocol).

- `docs/PROTOCOL.md` — the protocol, with citations (APK class/method, FCC doc, live capture).
- `ring/` — driver: `transport` (bleak + macOS attach-to-bonded-link), `codec` (framing/decoders),
  `commands` (LoraFit's request sequences), `audio` (memo pull/record, Ogg Opus muxer), `export` (→ tiny),
  `bridge` (always-on daemon), `cli`.
- `evidence/*.jsonl` — raw request/response hex + decoded values + timestamps, per capability.
- `docs/STATUS-R.md` — lane status (mirrors `~/.tiny/ring-20260919/STATUS-R.md`).

Safety: no OTA/DFU, no factory reset, no unbind (cmd 67) without owner OK.

## Install

```sh
python3 -m venv .venv && .venv/bin/pip install -e .   # bleak, typer
brew install ffmpeg                                    # optional: .wav next to every .opus memo
```

Auth for posting to tiny: the Mac's fleet device credentials in `~/.tiny/device.json` (`deviceId` + `token`).
Both doors (`/api/health/ingest`, `/api/health/media`) take that pair in the JSON body — no session cookie.

## Quick start

```sh
ring-cli scan                          # who is advertising (a ring bonded to a phone will NOT show up)
ring-cli battery -a <uuid-or-mac>      # {"battery_percent": 100, "charging": 1}
ring-cli hr --seconds 30               # live HR stream (0 samples = ring is not on a finger)
ring-cli sync --days 2                 # steps / sleep / health-record history
ring-cli audio-pull                    # download on-ring voice memo(s) → captures/memo.opus (+ .wav), then clear
ring-cli audio-post captures/memo.opus # push a memo to tiny → inbox item `ring_memo`
ring-cli bridge -a <uuid> --evidence ~/.tiny/ring/bridge.jsonl --days 2 --flush-s 60
```

`-a` accepts a CoreBluetooth UUID (macOS) or the ring's MAC (Linux). Without it the CLI scans for the first ring —
which will **bond the first ring it finds to this Mac**, so pass the address when more than one ring is around.

## The bridge (daemon)

`ring-cli bridge` keeps one BLE session open and turns the ring into a tiny health device:

```
connect → handshake (time, app-info, auto-HR every 5 min, features, info, battery)
        → history sync (steps / sleep / HR+SpO2+temp records for --days)
        → memo sync   (0x3D count → 0x40/0x34 pull → POST /api/health/media → ring clears)
        → live listen (cmd 11 HR, 6 battery, 24 SpO2, 21 temp, 40 button, 29 steps)
        → flush every --flush-s to POST /api/health/ingest; resync every --resync-s; auto-reconnect
```

Behaviour worth knowing:

- **One bridge only.** `~/.tiny/ring/bridge.pid` names the live process; a second `ring-cli bridge` refuses to start
  (two bridges = every sample posted twice — it happened). Kill the **python** process, not a shell wrapper.
- **Sharing the ring with another agent — do not kill the bridge.** `touch ~/.tiny/ring/pause` → the bridge flushes and
  disconnects within ~1 s, then waits; `rm ~/.tiny/ring/pause` → it reconnects. Lane etiquette also says write
  `RING2 MINE` / `RING2 BACK` in `~/.tiny/ring-20260919/INBOX-R.md`.
- On macOS a ring **bonded to this Mac** is usually already connected by the system; the transport attaches to that
  CBPeripheral first and scans only as a fallback. Several processes can share the link — notifications fan out to
  every subscriber — so quick CLI reads work while the bridge runs.
- **Charging = in the cradle.** While `charging=1` the bridge skips day-0 sleep buckets (cradle time would become tonight's
  night) and debounces battery posts to one per 5 min unless the level/state changes.
- **Recording guard.** Memo sync first reads `0x2F` audio state and skips while any recording is in progress, so it never
  cuts a memo the owner is dictating. Pulled memos are written to `~/.tiny/ring/private/memos/memo-<utc>.opus` **before**
  the ring is asked to delete its copy; a `.posted.json` marker means tiny has it (server dedupes by sha256).
- Failed ingest posts (5xx / network) queue to a fallback jsonl; 4xx are dropped with the reason logged.

Logs: `~/.tiny/ring/bridge.err.log` (human lines), `~/.tiny/ring/bridge.jsonl` (every frame, hex + decoded).

## What the ring can and cannot do (measured)

| Capability | Status | Notes |
|---|---|---|
| Battery / charging | ✅ | cmd 6; ticks every ~30 s on the cradle |
| Steps / calories / distance | ✅ | cmd 29 live, cmd 33 history |
| Heart rate | ✅ | cmd 7 open → cmd 11 stream → cmd 8 close; auto-HR interval via cmd 30 |
| SpO2 / temperature | ✅ | cmd 24 / 21 live, cmd 36 health records (hr, spo2, temp/10) |
| Sleep | ✅ | cmd 34, per-bucket quality + movement |
| Button / gestures | ✅ | cmd 40 (1 press, 2→0 release); 4-tap starts an on-ring recording |
| Voice memo (on-ring) | ✅ | 0x40 stop-transfer → 0x34 stream → 0x36 clear; Opus 16 kHz mono, 40-byte frames |
| Live audio streaming | ✅ | 0x30 controlAudioMode → 0x32/0x33 frames |
| Find ring / alarms / time | ✅ | cmds 39, 65/69, 1 |
| Wear detection | ⚠️ | no dedicated push found; infer from HR (0 samples in 30 s = off finger) |
| OTA / factory reset / unbind | ⛔ | deliberately not implemented |

## Frame layout

```
FE FC  <cmd u16 LE>  <total u16 LE>  <index u16 LE>  <len u16 LE>  <payload…>     (10-byte header)
```
Multi-packet replies share `cmd`; the driver glues them by index and decodes once. Audio commands (0x32–0x34) are
never glued — every packet carries its own timestamp header. Tables and every decoder: `docs/PROTOCOL.md`.
