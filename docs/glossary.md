---
description: "The eight words this site uses precisely: frame, cmd, notify, memo, gateway, queue, endpoint, evidence."
for: "everyone — read once, then every page makes sense"
---

# Glossary

!!! tldr "In 10 seconds"
    A **frame** is one BLE write or notify; its second byte is the **cmd**. A **memo** is Opus audio the ring stored
    after four taps. A **gateway** is whatever holds the BLE link (phone or `ring-cli bridge`) and posts to tiny.
    The **queue** carries agent commands back to the gateway; the ring shows up in your fleet as an **endpoint**.

| word | means | where |
|---|---|---|
| **frame** | one packet on the wire: 10-byte header `FE FC · cmd · total · index · len`, then payload. Long replies span several frames, `index` counting up | [Framing](protocol/framing.md) |
| **cmd** | the one-byte command id, identical in request and reply (`07` opens heart rate, `0B` carries the ticks). Hex here, decimal in the raw JSON | [Commands](protocol/commands.md) |
| **write / notify** | direction: the host **writes** to `33F3`, the ring **notifies** on `33F4`. Nothing uses a GATT read | [Protocol](protocol/index.md) |
| **memo** | a voice note the ring stores in flash after four taps: `u32 counter · u16 0 · 12 × 40 B Opus` per packet, 16 kHz mono. Pull `40`/`34`, delete `36` | [Audio](protocol/audio.md) · [Voice memos](tiny/memos.md) |
| **live stream** | the same Opus packets streamed while you talk (`30` mode 1/2, `32`/`33`). Refused on the charger | [Audio](protocol/audio.md) |
| **cradle** | the charger. A ring on it still reports HR ~80–103 and 31 °C; tiny drops them (`cradle_excluded`) | [Health platform](tiny/health.md) |
| **gateway** | whatever holds the ring's one BLE link and speaks HTTPS to tiny: the tiny iOS/Android app, or `ring-cli bridge` | [Phone gateway](tiny/gateway.md) · [Bridge](driver/bridge.md) |
| **queue** | `ring_commands` on the worker: the agent enqueues `find · battery · measure_hr · …`, the gateway claims and runs them over BLE, results return as events | [Agent tools](tiny/agent.md) |
| **endpoint** | the ring as a fleet device with capabilities, reachable with `use_device invoke` — a projection of the queue; the ring never talks HTTP | [Ring as endpoint](ENDPOINT.md) |
| **evidence** | `evidence/*.jsonl` and `captures/*`: request bytes, reply bytes, timestamp per proven behaviour. A row is ✅ only with a line here | [Full ledger](protocol/ledger.md) |
| **APK-only** | a command LoraFit can build that no capture or live run has exercised — documented, not proven | [Commands](protocol/commands.md) |
