---
description: "The 10-byte JY frame header, multi-packet replies, echo acknowledgements and pacing rules."
---

# Framing

Every message in both directions is one frame. All integers little-endian.
No checksum, no CRC, no sequence number beyond the packet index. **[APK: `hy7.buildPacket` / `parseReceivedData`] [LIVE]**

```
offset  size  field    notes
0       2     magic    0xFCFE → bytes FE FC on the wire
2       2     cmd      command id (decimal in the tables, hex in captures)
4       2     total    packets in this logical message — requests: 1
6       2     index    1-based packet index            — requests: 1
8       2     len      payload length N
10      N     payload
```

!!! note "Field order"
    `total` comes **before** `index`. The first draft had them swapped; only
    multi-packet replies (history, audio) care, and the audio stream proved
    the order: 1522 packets arrived as `total=1522, index=1…1522`.

The receiver rejects a frame whose length is not `10 + len`. Payloads never
span frames except through the multi-packet mechanism below.

## Requests and acknowledgements

- **Queries** (`6`, `29`, `37`, `55`, `47`, `61`, …) get a reply with the
  same cmd and a data payload.
- **Settings** (`1`, `8`, `26`, `30`, …) are acknowledged by the ring
  **echoing the request frame back**. Set-time is the exception: the echo
  carries the decoded `Y u16 M D h m s` so you can verify the clock.
- **Streams** are unsolicited notifications: `11` live HR ticks, `40` button,
  `6` battery on the cradle every ~30 s, `62`… none of these are asked for
  per-frame.
- **Failure has no op.** There is no NAK. A measurement that cannot happen
  (HR off the finger) simply produces no ticks; the client times out.

## Multi-packet replies

History replies (`33` steps, `34` sleep, `36` records) come as a run of frames
with the same cmd; each frame is `total=1, index=1` and holds several
fixed-size **items** — the run ends with a **terminator** cmd (`42`, `43`,
`45`) carrying the day's 00:00 local timestamp. When the ring has nothing for
that day it sends the terminator alone. For the in-progress day the sleep run
may return items but **no `43`**; the driver idle-closes after 3 s.

Audio (`0x32/0x33/0x34`) is the true multi-packet case: `total`/`index` count
the packets of one recording, and every packet carries its own header, so the
driver passes them through (`PASSTHROUGH_CMDS`) instead of gluing.

## Pacing and keep-alive

| rule | value | source |
|---|---|---|
| gap between writes | ≥ 300 ms (150 ms during audio transfer) | [APK] `hy7` write queue |
| retries | a write that fails 3× is dropped | [APK] |
| heartbeat | cmd `62` (`0x3E`) every 2 s once features say storage=1 | [APK] [CAPTURE] |
| MTU | ring requests 512; write payloads chunk to MTU−3 | [LIVE] |
| silence after disconnect | 8–40 s before the ring advertises again | [LIVE] |

Sending two history requests 300–500 ms apart made the first one's terminator
vanish once — wait for the reply rather than trusting the pacing alone.

## Worked example

Set-time request and echo **[LIVE]**, 2026-09-19 11:27:51 local:

```
→ FE FC  01 00  01 00  01 00  07 00  b7 7e ae 6a 00 00 00
                                  ts6 = 0x6aae7eb7 local seconds, + 0x00
← FE FC  01 00  01 00  01 00  07 00  ea 07 09 13 0b 1b 33
                                  year 2026, month 9, day 19, 11:27:51
```

Live HR tick **[APK self-test vector]**:

```
FE FC  0B 00  01 00  01 00  07 00  29 FA 65 69 00 00  5F      → 95 bpm
```
