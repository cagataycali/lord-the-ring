# STATUS-R — Lane R (ring protocol + driver) — iteration 8 · 2026-09-19 16:53Z

Repo: github.com/cagataycali/lord-the-ring main @ HEAD (d033a83+) · worktree ~/lord-the-ring-lane · 11 tests green.

## NEW THIS ITERATION
- **macOS bond = best transport.** The RING initiates pairing (SMP Security Request, HID habit) → macOS re-bonded ring 2
  within 3 min of "Forget", with no BAS read. So I made it a feature: `system_connected_rings()` attaches to the
  macOS-held link via `retrieveConnectedPeripheralsWithServices([56FF])` → **10 ms connect, `ring-cli battery` 0.28 s
  end-to-end** (was ~10 s), no scanning, concurrent processes OK, link survives detaching. `Ring.__aenter__` tries it
  first. PROTOCOL §7d rewritten with the handover recipe (Forget in System Settings).
- **Bridge RUNNING in the background** on ring 2 via the system link (pid ~/.tiny/ring/bridge.pid, logs in
  ~/.tiny/ring/): handshake → history → posts every 60 s → tiny health. Health records (cmd 36) returned 2 REAL items
  today (11:54 HR 80/SpO2 99/31.0 °C, 12:19 HR 103/SpO2 97/31.0 °C — cradle artefacts; now tagged raw " charging").
- Radio policy posted to DYN/S/H: ring 2 = Mac hub ring (bonded, concurrent attach from the Mac, never claim), ring 1 =
  Pixel/LoraFit ring (never connect to it from the Mac or it bonds too).

## it6 (16:42Z)
- Owner note 16:15Z "ring 2 on my finger" vs the ring at 16:35Z: charging=1, steps=0, 0 HR samples in 30 s → still in the
  cradle. Bridge stays attached (macOS link) and will post real vitals the moment it comes off. Asked via dialog (unanswered).
- Lane H asks done (6a70549): no day-0 sleep while charging; battery debounce 5 min; pidfile guard — I had accidentally
  TWO bridges running 16:25–16:33Z (kill hit the sh wrapper) → rows in that window may be duplicated (H told).
- Ring 1 (SR116-088D) is ALSO bonded to the Mac now (my address-less `ring-cli battery` at 16:21Z scan-connected it before
  the attach-first change). It is "paired, not connected" and not advertising. Phone use needs Forget for it too.

## it7 (16:46Z) — voice memos → tiny inbox, end to end
- Lane H's /api/health/media door is live → `export.post_media` + `ring-cli audio-post` + `Bridge.sync_memos` (801382a).
  The owner's 6-min memo is on prod: hm_41a292fd… (201, inbox item, GET sha256-identical, re-post = 200 duplicate).
- Ring 1 explained: it is gatewayed by the owner's iPhone (tiny iOS build 101 RingGateway) — that is why it does not advertise.
  Ring 2 stays on the Mac bridge. Ring 2 still charging (16:42Z handshake), so still no real vitals.

## it8 (16:53Z) — handed the ring to the main agent (RING2 MINE 16:42Z); no BLE from me until RING2 BACK
- Shipped without the radio (add0357): recording guard (memo sync reads 0x2F and skips while a recording is live — so the
  bridge can never cut a memo the owner is dictating), pause-file handover (`touch ~/.tiny/ring/pause`) so nobody kills the
  bridge to borrow the ring, README turned into the operator manual (install, CLI, bridge behaviour, capability table).
- On return the bridge will pull + post whatever memo the owner just recorded (→ inbox `ring_memo`) automatically.

## OWNER DECISIONS NEEDED
1. Hub model OK? (Mac mini holds ring 2 permanently; LoraFit can't see it unless you Forget it in Bluetooth settings.)
2. `tools/launchd-bridge.sh install` to survive reboots (currently a nohup process).
3. Still: a ring ON A FINGER — ring 2 near the Mac is now the zero-effort choice: put it on, data flows within 60 s.
