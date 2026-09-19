---
description: "How the vendor app's own traffic was captured on a Pixel and matched byte-for-byte to the APK read and the driver."
---

# Live capture

The protocol was recovered three ways, and each way had to agree with the
other two before a row went ✅:

1. **[APK]** — read LoraFit's `BLEProtocolManager` (frame builder/parser) and
   `JiangYunRingDevice` (what it does with each reply).
2. **[CAPTURE]** — record the vendor app talking to a ring on an Android
   phone, at the HCI layer, and decode the ATT writes/notifies.
3. **[LIVE]** — replay the same bytes from this driver and keep the
   ring's answers in `evidence/*.jsonl`.

This page is the second one. The full capture ledger, in the order things were
found, is [dev/LIVE-CAPTURE.md](../dev/LIVE-CAPTURE.md).

## Recipe (Pixel, Android 14+)

1. *Developer options* → **Enable Bluetooth HCI snoop log** → *Enabled*, and
   the **snoop log socket** toggle → on. (`settings put secure bluetooth_hci_log 1`
   alone is not enough.)
2. Forward the socket and read it to a file — everything below is
   `tools/capture.sh`:

    ```sh
    adb forward tcp:8872 tcp:8872
    tools/capture.sh start lorafit          # background reader → captures/btsnoop_lorafit_<ts>.log
    tools/capture.sh mark "tap Start HR"    # timestamped marker per UI action → captures/markers.jsonl
    tools/capture.sh stop                   # decodes to .att.jsonl + .txt
    ```

3. Drive the vendor app: connect, open each screen, start/stop each
   measurement, and **mark** every tap so a frame can be matched to an action.
4. Decode: `python3 tools/btsnoop_att.py capture.log` — see
   [btsnoop decoder](btsnoop.md).

The stream is a standard **btsnoop v1** file (same framing as
`/data/misc/bluetooth/logs/btsnoop_hci.log` inside a bugreport, which also
works when the socket does not). 99 % of the bytes are LE advertising reports;
the ATT traffic is tiny.

!!! warning "The socket dies with the stack"
    Any Bluetooth restart on the phone (`svc bluetooth disable`, airplane
    mode) ends the stream. Reconnect and start a new file. Two lanes sharing
    one phone radio killed each other's captures twice.

## What the captures proved

- **Handles** `0x0017` write / `0x0019` notify, CCCD `0x001a ← 01 00`; MTU
  512 requested by the ring, 517 by the phone. The link was LE-encrypted
  (Just-Works legacy pairing) — the encryption is the phone's doing, the
  protocol itself has no auth.
- **The connect burst** (37 → 13-byte headerless → 68 → 55 → 29 → 6) and
  the app's handshake (0x2F, 0x3E every 2 s, 0x3D, 0x21×5 days, 0x01, 0x1A,
  0x08, 0x22, 0x24) — identical across two sessions.
- **HR start** = `0x07` then `0x1E 0000 173b 01 05`; off-finger → no `0x0B`
  frames and no error, the UI just says *Measuring…*.
- **SpO₂** `0x17 01` → echo → **`0x19` empty** = ended without value; the
  APK's `case 25` → `setBloodStatus(false)` confirms the meaning.
- **The interpreter screen uses the phone mic**, not the ring (only 0x2F/0x3D
  queries on the wire).
- LoraFit v89 exposes **no find-ring, alarms or temperature UI** for this
  ring; those commands exist only at the protocol level.
- Everything above matched the APK read and, later, the driver's own
  sessions **byte for byte** (66 frames in the first capture).

## Not captured from the vendor app

The on-ring 4-tap memo transfer (`0x3D → 0x40 → 0x34 → 0x36`) was never seen
from LoraFit — it needs a human tapping the ring during a capture window. It
was proven **[LIVE]** from the driver instead ([Audio](audio.md)).
