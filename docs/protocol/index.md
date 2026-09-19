---
description: "The JY ring protocol in one page: identity, GATT, chip, advertising, connection sequence — and how every claim is sourced."
---

# Protocol overview

The SR116 / JY-Y3 rings speak one plain GATT protocol that the LoraFit app calls
**"JiangYun (JY) ring"** (`BLEProtocolManager`, log tag `JY RING`). It is
write/notify on two characteristics, a 10-byte frame header, little-endian
integers everywhere, **no checksum and no authentication**. This section is
the complete reference; the single-file ledger with every finding in the order
it was made is [PROTOCOL.md](../PROTOCOL.md).

## How claims are labelled

| tag | means | where the proof lives |
|---|---|---|
| **[APK]** | read from the decompiled LoraFit app (`com.wq.lorafit`, jadx) | `docs/raw/*.java` |
| **[CAPTURE]** | seen on the air between the vendor app and a ring (Pixel HCI snoop) | `captures/*.log`, `*.att.jsonl` |
| **[LIVE]** | this driver did it against a real ring | `evidence/*.jsonl` (hex + decoded + timestamp) |

Anything carrying only **[APK]** is *not yet proven on the metal* and is written in italics as *inferred*.

## The family

LoraFit is a multi-product app. It carries four radio stacks; the ring path is
chosen at connect time by GATT contents:

| path | selector | devices |
|---|---|---|
| **JiangYun ring** (`hr7` / `hy7`) — *this protocol* | a service whose UUID contains `56FF` | SR116-xxxx, JY-Y3-xxxx |
| JieTuo ring (`vr7`) | services `6800/6801/6802` | other rings — different chip and protocol, not covered |
| Jieli RCSP | `AE00/AE01/AE02`, `libjl_*.so` | earbuds, glasses |
| huahen earbud layer | `DF97/DF98/DF99` | earbuds |

The two rings we own are the same firmware (`0x0098` = 152) with different
labels: the advertised name is `<model>-<last 4 hex of MAC>`, a per-unit
sticker, not a family prefix. Filter on the manufacturer id instead.

## Radio and chip [LIVE]

- **Chip: Dialog / Renesas DA14xxx.** The GATT table carries service `FEF5`
  with the full SUOTA (Dialog OTA) characteristic set. **Never write to it.**
- PnP ID (`2A50`) = `01 ac05 2002 1001` — vendor `0x05AC`, product `0x0220`.
  The ring also advertises HID `0x1812`; that combination is why macOS bonds it
  as a *Mouse* ([macOS transport](macos.md)).
- A second vendor service `FF12` (`FF15` write-without-response, `FF14`
  notify) exists, is never used by LoraFit, and is untouched.
- MTU negotiates to **512**. No Device Information strings.

## Advertising [LIVE]

```
local name      SR116-088D | JY-Y3-011A            (per unit)
service UUIDs   FEF5, 1812                          (16-bit list)
manufacturer    company id 0x594A ("JY")
                mac[6] | fw u16 | 3a00 | 4800 | 01 01 | 00×4
```

The MAC is in clear (the `BleVendorDataParser` XOR-0xAD layout in the APK
belongs to the earbud layer and does **not** apply). A ring **stops
advertising while a central holds it** — an empty scan means "somebody else has
it", and after a disconnect it stays silent for 8–40 s.

## GATT [APK] [LIVE]

| role | UUID | handle (both rings) |
|---|---|---|
| service | `000056ff-0000-1000-8000-00805f9b34fb` | — |
| write (host → ring) | `000033f3-…` | `0x0017` (write + write-without-response) |
| notify (ring → host) | `000033f4-…` | `0x0019`, CCCD `0x001a` |
| battery (BAS) | `2A19` | `0x002c` — **lies** (read 100 % while cmd 6 said 77 %); use cmd 6 |
| SUOTA (OTA) | `FEF5` + Dialog chars | `0x0001–0x0013` — never touch |

## Connection sequence

What the ring does on its own the moment a central subscribes to `33F4`
**[LIVE]**, in this order:

1. cmd **37** device info — `fw u16 | mac[6] | manufacturer u16 | model u16`
2. a **headerless 13-byte frame** `0c | fw | mac | 3a00 | 4800` — the same bytes as the advertising data (recognise it, don't log it as garbage)
3. cmd **68** name — `len u8 | ASCII`
4. cmd **55** features — `remote_recording u8 | storage u8` (both rings: `00 01`)
5. cmd **29** step snapshot
6. cmd **6** battery — `percent u8 | charging u8`

What LoraFit then sends **[APK] [CAPTURE]** — mirrored by `ring-cli handshake`:

1. cmd **1** set-time → ring echoes `Y u16 M D h m s`
2. cmd **26** app info — `00` + 12-byte app id (identity, not a secret)
3. cmd **7** open HR (or **8** close) → **30** auto-HR `00 00 17 3B <on> <interval_min>` (00:00–23:59, 5 min)
4. cmd **55** query features → if storage is on, cmd **62** heartbeat every 2 s
5. writes paced **≥300 ms** apart (150 ms during audio); a write that fails 3× is dropped

No pairing, no challenge–response, no key exists anywhere in this path.

## Where next

- [Framing](framing.md) — the header, multi-packet replies, echo acks
- [Commands](commands.md) — every command id with payload and reply
- [Health data](health.md) · [Audio](audio.md) · [Time](time.md)
- [Live capture](live-capture.md) · [btsnoop decoder](btsnoop.md) · [macOS transport](macos.md)
