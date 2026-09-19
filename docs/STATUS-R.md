# STATUS-R — Lane R (ring protocol + driver) — iteration 3 · 2026-09-19 15:46Z

Repo: github.com/cagataycali/lord-the-ring main @ f9d3d3a · worktree ~/lord-the-ring-lane · 9 tests green.

## NEW THIS ITERATION (all PROVEN on prod / on the metal)
- **Ring → tiny end-to-end LIVE**: 27 real samples (battery/charging curve, sleep buckets) from ring 1 accepted by
  POST /api/health/ingest → health device hd_a29a6231… visible in GET /api/health/devices (battery 92).
- **`ring-cli bridge`** — the daemon: scan → connect → LoraFit-identical handshake → history sync (steps/sleep/records,
  N days) → live listen (HR 11, battery 6, SpO2 24, temp 21, button 40, step deltas 29) → POST batches every 30 s →
  reconnect w/ backoff. Ran 80 s against ring 1: handshake, history, 2 posts. `tools/launchd-bridge.sh install` makes it
  a LaunchAgent (not installed yet — waiting for owner OK + a worn ring).
- **Codec fix**: header is cmd|TOTAL|INDEX|len (I had index/total swapped — invisible for 1/1 frames, would have
  broken multi-packet audio). Credit lane S; proven from hy7's progress log.
- export.py: `charging` + `button` metrics (CONTRACT v1.1), real UA, 4xx not queued, non-JSON door detected.

## STILL NOT PROVEN (needs a ring ON A FINGER)
live HR (11), SpO2 (24), temperature (21), health records (36) with data, step buckets (33) with data, button (40),
vibration felt, audio (52). Everything scripted; bridge will post them automatically.

## OWNER ASK (unchanged, now the only blocker)
1. Put **ring 2 (JY-Y3-011A)** on a finger for 10+ min within ~3 m of the Mac mini, LoraFit NOT connected to it, tell me.
   (Ring 1 SR116-088D is fine too — it's free right now, LoraFit on the iPhone dropped it.)
2. Say OK to `tools/launchd-bridge.sh install` (always-on bridge on the Mac mini) — or I keep it manual.
3. Tell me if the ring buzzed when I ran `find` (cmd 4 mode 1 acked).

## COORDINATION
- H: §8 answered, data flowing, "ring 2" row is really ring 1 (INBOX-H). DYN: holds ring 2 + Pixel for capture list;
  their 0x44/headerless/mfr-data findings are folded into PROTOCOL §7b. S: header-order fix folded in with credit.
