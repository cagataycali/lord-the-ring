---
description: "The phone as ring gateway: what the tiny iOS and Android apps do with the ring, and what a port must get right."
---

# Phone gateway

In daily use the ring's one BLE link belongs to the phone in your pocket. The
tiny app (iOS build ≥ 101, Android) carries a **RingGateway** that does what
this repo's bridge does, without a computer.

## What the gateway does

1. **Scan** for advertisers named `SR\d+-…` / `JY-…` or carrying manufacturer
   id `0x594A`; connect; subscribe to `33F4`.
2. **Handshake** — set time (cmd 1), app info (26), auto-HR schedule (30),
   features (55); decode the connect burst (37, 13-byte headerless echo, 68,
   55, 29, 6).
3. **History** — 33/34/36 for day 0 and day 1, waiting for each terminator
   (42/43/45) before the next request.
4. **Live** — open HR (7), post every cmd 11 tick, close (8) on end (17).
5. **Flush** samples to `/api/health/ingest` with the phone's fleet device
   token from the Keychain / encrypted prefs.
6. **Commands** — claim the agent's queued `ring_command`s (`find`,
   `battery`, `measure_hr`, `memo_pull` …) and post results
   ([Agent tools](agent.md)).

## Codec in two languages

The frame codec is small enough to be re-implemented per platform rather than
shared: `RingCodec.swift` (iOS, 13 tests) and `RingCodec.kt` (Android, 9
tests) both implement `FE FC | cmd | total | index | len | payload`, `ts6`
local seconds, the history item layouts and the device-info burst. Python's
`ring/codec.py` and `tests/test_codec.py` are the reference vectors — copy
the hex from there.

## Things a port must get right

- **Header order is `total` then `index`.** Only multi-packet audio proves it.
- **Pace writes ≥ 300 ms** and wait for history terminators; two requests too
  close lost a `43` once.
- **The 13-byte headerless frame** after device info is the advertising
  data echoed — parse it, do not log it as garbage.
- **No failure op.** HR/SpO₂ off the finger = silence. Time out at 30 s and
  say "not worn".
- **Cradle awareness.** With `charging = 1` skip day-0 sleep and tag vitals
  `charging`.
- **Memos** — check `0x2F` first, never pull while state `0x10`; delete
  (`0x36` echo) only after `/api/health/media` returned 2xx.
- **iOS bonding.** iOS does not adopt the ring the way macOS does, but
  CoreBluetooth state restoration is needed to keep the link across
  backgrounding.
- **Two rings.** Keep a device row per MAC; labels are the user's words.

## Status

| gateway | link + handshake | live HR | history | memos | commands |
|---|---|---|---|---|---|
| iOS `RingGateway.swift` | ✅ (both rings, build 102) | ✅ | ✅ | 🟡 port from `ring/audio.py` | 🟡 |
| Android `RingGateway.kt` | ✅ | ✅ | ✅ | ❌ | ❌ |
| Mac `ring-cli bridge` | ✅ | ✅ | ✅ | ✅ | reference |

The live matrix is maintained in [Takeover](takeover.md).
