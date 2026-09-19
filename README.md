# lord-the-ring

Reverse-engineered protocol + Python driver for the **SR116-088D** BLE smart ring
(HUADU, FCC 2BSR6-SR116, HR3918 optical sensor, companion app **LoraFit** — Android `com.wq.lorafit`).

- `docs/PROTOCOL.md` — the protocol, with citations (APK class/method, FCC doc, live capture).
- `ring/` — driver: `transport` (bleak), `codec` (framing/checksum), `commands`, `cli`, `export`.
- `evidence/*.jsonl` — raw request/response hex + decoded values + timestamps, per capability.
- Lane coordination lives in `~/.tiny/ring-20260919/` (STATUS-R.md, INBOX-R.md, CONTRACT.md).

Safety: no OTA/DFU, no factory reset without owner OK.
