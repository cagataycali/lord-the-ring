---
description: "How the ring becomes part of tiny.technology: gateway, worker, agent — and which piece lives where."
---

# tiny is the app

The ring cannot speak HTTP. Something near it has to hold the BLE link and
relay — LoraFit did that with the vendor's cloud behind it. In tiny the same
job is done by a **gateway** you already own, posting to a **health platform**
on your account, read by **your agent**.

```mermaid
flowchart LR
  R((ring)) -- BLE 56FF --> G
  subgraph G[gateway]
    direction TB
    P[tiny iOS / Android<br/>RingGateway]
    M[ring-cli bridge<br/>Mac · Pi]
  end
  G -- "/api/health/ingest<br/>/api/health/media" --> W[tiny worker<br/>health · media · inbox · ring_commands]
  W -- health_summary · health_query · ring_command --> A[agent]
  W --> UI[/health page · iOS · Android · chat cards/]
  A -- "find · measure_hr · memo_pull" --> W -- claim / result --> G
```

| piece | where | what it does |
|---|---|---|
| **Phone gateway** | tiny iOS ≥ 101 `RingGateway.swift` · Android `fleet/RingGateway.kt` | scans for `SR\d+-` / `JY-` rings, runs the handshake, streams HR, pulls history, posts samples. The default for a ring you wear. [Phone gateway](gateway.md) |
| **Mac bridge** | this repo, `ring-cli bridge` | same contract from a desk machine; the reference implementation. [Bridge](../driver/bridge.md) |
| **Health platform** | tiny worker `/health/*`, D1 + R2 | devices, samples, day summaries, media, alert rules. [Health platform](health.md) |
| **Voice memos** | worker `/health/media`, inbox `ring_memo` | memo file → inbox item with audio + transcript. [Voice memos](memos.md) |
| **Agent tools** | `health_summary`, `health_query`, `health_devices`, `ring_command` | the agent reads your vitals and reaches the ring through a command queue the gateway claims. [Agent tools](agent.md) |
| **Endpoint enrolment** | plan | the ring as a fleet *endpoint* device with its own panel. [Endpoint](../ENDPOINT.md) |
| **Takeover matrix** | [tiny/takeover.md](takeover.md) | every LoraFit feature vs. tiny, with status |

## Identity and auth

- The gateway authenticates with its **fleet device token** (`~/.tiny/device.json`
  on a computer; Keychain / EncryptedSharedPreferences on a phone) — never a
  session cookie. The token can be revoked from the Devices page.
- Each ring becomes a **health device** row (`hd_…`) keyed by its MAC, with a
  label you choose ("silver", "black") — the agent says the label, never the MAC.
- The ring itself has no identity beyond that MAC and no secret at all.

## Two rings, one owner

The rings are labelled per unit, not per model; you can wear one on each hand
and both sync to the same phone. Each keeps its own device row, summaries and
memos. The agent picks by label or by "the one with the latest reading".
