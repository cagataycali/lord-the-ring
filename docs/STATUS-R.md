# STATUS-R — Lane R (ring protocol + driver) — iteration 4 · 2026-09-19 16:16Z

Repo: github.com/cagataycali/lord-the-ring main @ 336ff9f · worktree ~/lord-the-ring-lane · 10 tests green.

## NEW THIS ITERATION (PROVEN on the metal)
- **VOICE MEMO PATH WORKS**: `ring-cli audio-pull` downloaded a 6 min 05 s recording from ring 2 (1522 × 0x34 packets,
  18 264 Opus frames) → pure-python Ogg Opus muxer → .opus + .wav (ffmpeg); spectrogram shows real room audio.
  `0x36 <remaining>` is pushed BY THE RING after the stream; echoing it deletes the file (count → 0). PROTOCOL §7c.
- **Audio packet format corrected**: `u32 seconds (start time, +1 per packet) | u16 0 | 12×40 B Opus (TOC 0xB8)`.
- **`controlAudioMode(1)` on the charger** → state 0x40, no streamed frames, BUT the ring records to flash (that is
  where the 6-min file came from). "Mic gated by charging" is false; streaming is what's gated.
- **ROOT CAUSE of rings vanishing from every scanner: macOS auto-paired both rings as a "Mouse"** (PnP VID 0x05AC/PID
  0x0220 + HID 0x1812) and bluetoothd held them connected. Forgotten via System Settings (blueutil can't); both
  advertise again. `ring-cli info` no longer reads BAS 0x2A19 (the likely trigger) unless `--bas`. PROTOCOL §7d.
- Transport: 0x32/0x33/0x34 bypass reassembly; connect scans up to 45 s first (ring is silent ~40 s after a disconnect).
- Header order fix (TOTAL|INDEX) from it3 confirmed against real multi-packet traffic (1522/1522).

## PRIVACY
Captured audio + its evidence JSONL live in ~/.tiny/ring/private/ (git-ignored). Nothing uploaded. The 6-min file was
recorded unintentionally by my own 0x30 test on the charger; owner may delete it.

## STILL NOT PROVEN (needs a ring ON A FINGER)
HR 11 / SpO2 24 / temp 21 / health records 36 with data / step buckets / button 40 / streamed online audio 0x32/0x33.

## OWNER ASK
1. Put a ring on a finger 10+ min near the Mac mini (either ring, both free now) and tell me.
2. OK to `tools/launchd-bridge.sh install` (always-on bridge)?
3. Did the ring vibrate on `find`? (it acked)
