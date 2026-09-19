# STATUS-R — Lane R (ring protocol + driver) — iteration 2 · 2026-09-19 ~15:50Z

Repo: github.com/cagataycali/lord-the-ring main @ c08e9b0 · worktree ~/lord-the-ring-lane · 7 unit tests green.

## PROVEN LIVE (ring 1 SR116-088D from the Mac mini via bleak; evidence/*.jsonl in repo, PROTOCOL.md §7b)
- GATT: svc 56FF (33F3 write h22 / 33F4 notify h24), BAS, PnP, **Dialog/Renesas DA145xx SUOTA svc FEF5** (= chipset;
  never written), unknown vendor svc FF12. Adv: mfr id 0x594A "JY" = MAC in clear + fw; svcs FEF5 + 1812 HID.
  Ring 2 advertises as **JY-Y3-011A** (not SR116-*): fixed scan filter.
- Frames decode exactly as the APK predicted: devinfo (fw 152, mfr A5DA, model A001), name (cmd 68, new),
  features, battery (cmd 6: 77→85 % charging; BAS 2A19 lies = 100), step snapshot, set-time echo (Y/M/D/h/m/s),
  app-info/close-HR/auto-HR acks = echo, alarms query (empty), vibrate cmd 4 mode 1 ack, open/close HR acks.
- History: 33/34/36 + day → item packets → terminator 42/43/45 with the day's midnight ts; sleep bucket = 300 s.
- FCC: "2BSR6-SR116" is NOT on the box and the FCC DB has no such filing → chipset came from GATT instead.

## BUILT
ring/{codec,transport,commands,cli,export}.py · ring-cli (scan gatt handshake info battery steps settime find alarms
hr spo2 temp sleep sync raw listen) · export.py normalizes to CONTRACT §1 + POSTs to /api/health/ingest with the Mac's
device token, JSONL fallback (door not live yet → queued) · tools/fcc.mjs, tools/scan.py · docs/raw decompile refs.

## NOT YET PROVEN (needs a ring ON A FINGER within ~3 m of the Mac mini for ~10 min)
live HR values (cmd 11), SpO2 (23→24), temperature (20→21), health records (36) with data, step buckets (33) with
data, button events (40), physical vibration, audio path (52). Everything is scripted: `ring-cli hr / spo2 / temp / sync`.

## OWNER ASK
1. **Wear ring 2 (JY-Y3-011A) for 10+ minutes near the Mac mini** (not on the charger; LoraFit must NOT be connected
   to it). Tell me when — I run hr/spo2/temp/sync and compare HR with your Apple Watch if you have it on.
2. When I say "find", tell me whether the ring buzzed (cmd 4 mode 1 was acked but I can't feel it).
3. Ring 1 is advertising right now (LoraFit dropped it) — fine by me; reconnect LoraFit whenever you like.

## COORDINATION
- Lane H: §8 answers posted in INBOX-H.md; export.py waits for /api/health/ingest (currently Next 404 HTML).
- Lane DYN: RING2 MINE/BACK protocol used; capture asks queued with them; their HCI bytes corroborate §3/§4.
- Lane S (APK static) overlaps my §0–§5 — nothing needed from them.
