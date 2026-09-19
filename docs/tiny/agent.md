# The agent reaches the ring — command queue

The ring has no radio to the cloud and the owner's **phone** holds its only BLE link (tiny iOS/Android `RingGateway`).
So "tiny, find my ring" cannot open a socket to the ring — it goes through a queue in the tiny worker
(`chatgpt-plugin-tinyai/src/health-ring.ts`, table `ring_commands`, migration 0042). Live since 2026-09-19 (both worker envs).

```
agent / web ──POST /api/health/ring/commands──▶ worker (pending) ◀──POST …/claim (device token)── phone gateway
agent ◀── GET …/commands/:id (poll ≤ 90 s) ──── worker (done)   ◀──POST …/:id/result ──────── phone gateway ⇄ ring (BLE)
```

## Commands (the contract a gateway must implement)

| cmd | args (validated server-side) | BLE sequence (PROTOCOL cmds, decimal) | result JSON the gateway posts |
|---|---|---|---|
| `find` | `mode` 1..3 (default 1) | 4 `vibrateLED(mode)` → echo | `{acked:true}` |
| `battery` | – | 6 → `pct, charging` | `{battery, charging}` |
| `status` | – | 37, 6, 0x2F audio state, 0x3D file count, 55 features | `{firmware, mac, battery, charging, audio_state, memo_count, features}` |
| `measure_hr` | `seconds` 5..120 (default 30) | 7 open → collect 11 ticks for `seconds` → 8 close (also ingest samples) | `{hr:[{ts,bpm}], avg, n}` — `n:0` ⇒ ring off finger |
| `measure_spo2` | – | 23 `01` → wait 24 (or 0x19 ended-without-value) → 23 `00` | `{spo2}` or `{spo2:null, reason:"no reading"}` |
| `set_auto_hr` | `enabled` bool, `interval_min` 1..60 (default 5) | 30 `00 00 17 3B <en> <min>` → echo | `{enabled, interval_min}` |
| `sync` | `days` 1..7 (default 2) | 33/34/36 per day → 42/43/45; ingest via /api/health/ingest | `{samples, days}` |
| `memo_pull` | – | 0x2F (skip if recording) → 0x3D count → 0x40, 1 s, 0x34 stream → 0x36 echo; POST /api/health/media | `{memos:[{id, duration_s}], remaining}` |

Never queued, never sent by tiny: 39 `deviceOperation` (reboot / factory reset), 67 unbind, SUOTA 0xFEF5. The Mac reference
driver mirrors this: `ring-cli raw 39|67` is refused unless `--i-own-this-ring` is passed (`ring.commands.guard_raw`).

## Doors

Owner door (session; the app proxies with `?userId` + `X-Internal-Key`):

- `POST /api/health/ring/commands {device_id, cmd, args?, requested_by?}` → `201 {command}`. `device_id` = `health_devices.id`
  (`hd_…`). Max 8 waiting per ring (429 `over_limit`). Unknown cmd / bad args → 400 with the reason sentence.
- `GET /api/health/ring/commands?device_id=&status=&limit=` → `{commands}` newest first.
- `GET /api/health/ring/commands/:id` → `{command}`; status `pending | claimed | done | failed | expired`.

Gateway door (device token — the fleet device's `{deviceId, token}`, same no-oracle rule as `/api/health/ingest`):

- `POST /api/health/ring/commands/claim {deviceId, token, device_ids?: ["hd_…"]}` → `{commands, poll_after_ms}` — every
  `pending` command for the user's rings (optionally only the rings this phone holds) becomes `claimed` by this device;
  re-claiming returns the same rows (idempotent). Poll every `poll_after_ms` (2 s while busy, 15 s idle); on iOS piggy-back
  on the background BLE wake-ups.
- `POST /api/health/ring/commands/:id/result {deviceId, token, ok, result?, error?}` → `{command}`; a second post is a
  no-op `duplicate:true`. Emits event `ring_command` for the owner's feed.

Expiry: anything not `done`/`failed` 10 minutes after creation flips to `expired` ("ring not reachable in time") the next time
anyone reads the queue — a stale *vibrate* never fires an hour later.

## Agent tool

`ring_command` (mounted with the `health_*` tools, `lib/chat/tools/health.ts`): `{device_id, cmd, args?, wait_s ≤ 90}` enqueues
and polls; returns `{ok, kind:"ring_command", command, note?}` — `note` explains a still-pending or expired command so the model
says "the phone hasn't reached the ring yet" instead of inventing a result. `action:"get"` re-checks an id, `action:"list"`
shows recent commands. The prompt hunk maps "find my ring" → `find`, "measure my heart rate now" → `measure_hr`,
"how much battery" → `battery`, "pull my memos" → `memo_pull`.

## Gateway status

| gateway | claim loop | find | battery/status | measure_hr/spo2 | set_auto_hr | sync | memo_pull |
|---|---|---|---|---|---|---|---|
| iOS RingGateway | ❌ (next: after build 102 lands) | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ |
| Android RingGateway | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ |
| Mac `ring-cli` (reference) | – | ✅ `find` | ✅ | ✅ | ✅ | ✅ | ✅ `audio-pull` |
