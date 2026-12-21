# Changelog

Versions come from `pyproject.toml`. One entry per release, newest first.
Dates are the day the work landed on `main`.

## Unreleased

- **second family** — RWfit SY15-B (`AB` frames, CRC-16/ARC, RW SDK v2):
  `ring/sy15_codec.py`, `ring-cli sy15 …` (scan, init, info, battery, steps,
  settime, find, vibrate, hr, spo2, temp, hrv, stress, sync, raw, listen),
  26 codec tests on captured frames, `docs/PROTOCOL-SY15.md`.
- **fix** — button events (cmd 40) now reach tiny health: `export.from_button`
  read the wrong key and dropped every press.
- **cli** — `audio-post` no longer defaults `--name`/`--ble-address` to one
  particular ring; both are optional.
- **tooling** — `tools/gen_cli_docs.py` works with current typer (its click fork) and documents
  sub-apps; `tiny/use_ring.mjs` routes SY15 through the same `ring-cli` and is
  configured by env (`RING_CWD`, `RING_CLI`, …) instead of fixed paths.
- **open-source prep** — raw btsnoop logs, decompiled LoraFit excerpts
  (`docs/raw/`, now cited by class · method), the venv symlink and capture runtime
  files left the tree; photo EXIF/GPS stripped; `.gitignore` hardened.

## 0.1.0 — 2026-09-19 — the ring, freed

The whole reverse-engineering effort landed in one day, in four parallel lanes
(APK static analysis, live HCI capture, driver, tiny health platform).

- **protocol** — frame format `FE FC | cmd | total | index | len | payload`
  (u16 LE, no checksum), GATT service `56FF` (write `33F3`, notify `33F4`),
  MTU 512, no authentication. 40+ commands mapped from the LoraFit APK and
  confirmed byte-for-byte against an HCI snoop of the vendor app itself.
- **live proven** — device info (37), name (68), features (55), battery +
  charging (6), step snapshot (29), set-time (1, local epoch seconds), app info
  (26), HR open/close/tick (7/8/11, end marker 17), auto-HR (30), history
  (33/34/36 → terminators 42/43/45), alarms (69), vibrate (4), heartbeat (62).
- **audio** — on-ring voice memos: `0x2F` state → `0x3D` count → `0x40` →
  `0x34` stream (12 × 40-byte Opus frames per packet, 16 kHz mono, 20 ms) →
  `0x36` echo deletes. Pure-python Ogg Opus muxer; `.wav` via ffmpeg.
- **driver** — `ring-cli` (scan, gatt, info, battery, steps, settime, find,
  alarms, hr, spo2, temp, sleep, sync, raw, listen, audio-state/pull/post/
  record, handshake, bridge). macOS transport attaches to the system-held
  bonded link in ~10 ms instead of scanning.
- **bridge** — long-running daemon: handshake → history → memo sync → live
  vitals → `POST /api/health/ingest` and `/api/health/media` on
  tiny.technology. Pidfile guard, pause-file handover, cradle-artefact tagging.
- **capture tooling** — Pixel HCI snoop recipe (`tools/capture.sh`),
  btsnoop → ATT JSONL decoder (`tools/btsnoop_att.py`), GATT dump.
- **tiny** — `use_ring.mjs` local agent tool; health platform, iOS/Android
  gateways and inbox voice memos live in the tiny app (documented under
  *tiny* in the docs).
- **docs** — this site, README, protocol reference, community files.
