# STATUS-R — Lane R (ring protocol + driver) — iteration 1 · 2026-09-19 ~15:25Z

Repo: github.com/cagataycali/lord-the-ring (private) · worktree ~/lord-the-ring-lane · head see `git log`.

## Proven (from APK — not yet on the metal)
- Family identified: **"JiangYun (JY) ring"**, vendor SDK `com.watchfun.bleManager` (class JiangYunRingDevice /
  BLEProtocolManager, log tag "JY RING"). NOT Colmi/QRing/YC/DaFit. Chip-agnostic plain GATT.
- GATT: service **0x56FF**, write **0x33F3**, notify **0x33F4**, + standard BAS 0x180F/0x2A19.
- Frame: `FE FC | cmd u16 | idx u16 | total u16 | len u16 | payload` LE, **no checksum**. Timestamps = 6-byte LE
  local-time seconds.
- 40+ commands mapped with payload layouts (docs/PROTOCOL.md §4): time, user, battery, live HR (7 → cmd-11 stream
  `ts6+bpm`, verified against the APK's own test vector = 95 bpm), SpO2 (23→24), temperature (20→21, /100 °C),
  steps now (29), step history (33, 16-B items), sleep (34, 8-B items quality+motion), health records (36, 14-B
  items HR/SpO2/temp), device info (37: fw, MAC, mfr 0x22EB, model), features (55), alarms (65/69), vibrate/find
  (4), button events (40), unbind (67), multi-sport realtime (27), offline Opus audio (52/61/63/64/47/48/49).
- BP/HRV: request cmd 15 exists but the APK has **no parser branch** for a reply → likely unsupported on SR116.
- Advertising manufacturer data (huahen layer): cid 0x22EB, pid, state, MAC XOR 0xAD — codec implemented.

## Built
- `ring/codec.py` (frame + all decoders), `ring/transport.py` (bleak, GATT dump, reassembly, evidence JSONL),
  `ring/commands.py` (one fn per capability), `ring/cli.py` (`ring-cli scan|gatt|info|battery|hr|spo2|temp|steps|
  sleep|sync|settime|find|alarms|raw|listen`). Installed in `.venv` (uv, py3.12).

## Blocked
- **No ring on air**: three scans (12 s + 20 s + 20 s) from the Mac mini saw 40 advertisers, zero SR1*/0x56FF/0x22EB.
  Ring 1 is held by LoraFit on the iPhone; ring 2 presumably in the box/on charger.

## OWNER ASK
1. **Take ring 2 out of the box, charge it ≥1 min, then take it OFF the charger and leave it within 2 m of the Mac
   mini.** (If it never advertises: press/tap it once — some JY rings need a wake.) Keep ring 1 on LoraFit as the
   reference. Then I run `ring-cli gatt` + `info` + `hr` and prove every row.
2. Optional: wear ring 2 + Apple Watch for a 60 s HR comparison when I ask.
3. Do NOT need the Pixel signed in — the APK is already pulled (adb) and decompiled.

## Next
- FCC 2BSR6-SR116 internal photos via headless Chrome → chipset.
- Live proof loop as soon as ring 2 advertises; `ring/export.py` once H publishes the ingest endpoint.
