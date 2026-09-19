---
description: "How the ring keeps time: 6-byte local-epoch seconds, the set-time echo, and what that means for UTC."
---

# Time

The ring has no notion of time zones. Every timestamp it stores or sends is
**local wall-clock seconds** — `UTC epoch + tz offset` — in a **6-byte
little-endian** field (`ts6`). Effectively a u32 with two zero bytes.

```
0x6aae7eb7 → 1789818551 → 2026-09-19 11:27:51  *local*
```

Convert with `utc = ts6 − tz_offset_seconds` using the offset of the phone that
set the clock (`BleCommonUtils.deviceTimestampToUtcTimestamp` in the APK).

## Setting the clock

```
→ cmd 1   ts6 + 00
← cmd 1   year u16, month u8, day u8, hour u8, min u8, sec u8     (decoded echo)
```

LoraFit sets the time on every connect; so does `ring-cli handshake` and the
bridge. If the ring has been off its charger and out of range for days its
clock drifts; history pulled before a set-time carries the drifted stamps.

## Where time shows up

| where | field | notes |
|---|---|---|
| live ticks (11, 24, 21) | `ts6` | ring clock at the tick |
| history items (33/34/36) | `ts6` | 34 = **bucket end**, minute `:59` style; 33 = bucket start |
| terminators (42/43/45) | `ts6` | 00:00 of the requested day |
| audio packets (0x32–0x34) | `u32` | ring clock **at recording start**, then **+1 per packet** — a counter, not a per-packet stamp |
| health platform | ISO-8601 UTC | the gateway converts once, with its own zone |

The audio counter matters: a memo's real start is packet 1's value; its length
is `packets × 240 ms`, not the counter span.
