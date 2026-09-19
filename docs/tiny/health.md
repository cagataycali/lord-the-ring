---
description: "The tiny health platform the ring feeds: sample contract, devices, day summaries, the /health page and the inline chat card."
---

# Health platform

The health platform is generic — the ring is its first real device. It lives
in the tiny worker with D1 for rows and R2 for media, fronted by the web app
and the phones.

## Ingest

`POST /api/health/ingest` — **no session**; body carries the fleet device
credentials and a batch of samples:

```json
{"deviceId": "…", "token": "…",
 "device": {"name": "JY-Y3-011A", "ble_address": "…", "firmware": 152, "label": "black"},
 "samples": [
   {"ts": "2026-09-19T15:51:40Z", "metric": "heart_rate", "value": 85, "unit": "bpm", "raw": "0b …"},
   {"ts": "2026-09-19T15:51:40Z", "metric": "charging", "value": false},
   {"ts": "2026-09-19T15:50:00Z", "metric": "sleep_stage", "value": 2, "session": "sl_<mac>_<night>"}
 ]}
```

| metric | unit | source cmd |
|---|---|---|
| `heart_rate` | bpm | 11 live, 36 records |
| `spo2` | % | 24 live, 36 records |
| `temperature` | °C | 36 records (tenths → °C) |
| `steps` · `calories` · `distance` | count · kcal · m | 29 snapshot, 33 buckets |
| `sleep_stage` | code, with `session` | 34 buckets (300 s) |
| `battery` · `charging` | % · bool | 6 |
| `button` | event | 40 |

Rules the platform applies: `raw` is printable ASCII ≤ 128 chars; a
`charging` sample marks the device row (`charging`, `charging_ts`) so vitals
measured in the cradle can be down-weighted; the client must send a real
`User-Agent` (the edge rejects bare `python-urllib`).

## Devices and summaries

- `GET /api/health/devices` — one row per ring: name, label, firmware, battery,
  charging state, last sync, `synced_by` (which gateway).
- `GET /api/health/summary?day=` — the day: resting/min/max/latest HR, SpO₂,
  temperature, steps, sleep total and stages, battery. Sleep **sessions under
  10 minutes** or with only unknown stages are ignored; the longest session
  ending that day wins.
- `GET /api/health/samples?metric=&from=&to=` — the series behind any chart.
- Notes and alert rules: `/api/health/notes`, `/api/health/rules` (e.g. "tell
  me if resting HR is above 70 for three mornings").

## Where you see it

- **tiny.technology/health** — the day view (sparkline, sleep bar, battery),
  device cards with labels, memo list. Desktop and phone layouts.
- **In chat** — `health_summary` / `health_query` results render as an inline
  *health card* (`kind: "health"`, views `summary` and `series`) on web, iOS
  and Android; the same card is what the agent shows when you ask *"how did I
  sleep last night?"*.
- **Morning brief** — the agent's daily brief gets a `healthBrief` line when
  data exists.

## Demo mode

A per-day seeded demo dataset exists for accounts without a ring
(`/api/health/demo`), so the page and the card can be seen before buying
hardware. It is deleted the moment real samples arrive.
