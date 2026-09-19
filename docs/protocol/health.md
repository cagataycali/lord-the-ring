---
description: "Heart rate, SpO₂, temperature, steps, sleep and health records — item layouts, the day-history dance, and the cradle artefacts to ignore."
---

# Health data

Everything the ring measures reaches the host either as a **live tick** while a
session is open, or as **history items** pulled per day. Both use local-time
`ts6` stamps ([Time](time.md)).

## Live heart rate

```
→ cmd 7                       open
← cmd 11  ts6, hr u8          one tick every ~5 s while the finger is in
← cmd 17  (empty)             the ring ended the session (LoraFit never saw this; found live)
→ cmd 8                       close (echoed)
```

**No ticks = not on a finger.** There is no failure op; a client should treat
30 s without a tick as "off finger" — that is also the only wear-detection
signal the ring offers. Each live measurement also creates a **health record**
(cmd 36 item) on the ring.

## SpO₂ and temperature

- SpO₂: cmd **23** toggles a measurement; values arrive as cmd **24** ticks
  (`ts6, spo2 u8`). If it cannot measure (cradle, off finger) the ring pushes
  cmd **25** *ended without value* and nothing else. **[CAPTURE]**
- Skin temperature: cmd **20/21** exist in the APK but LoraFit does not use
  them on this ring; temperature comes from the **records** below,
  in tenths of °C. Cradle readings of ~31 °C are the charger, not skin.

## Steps, calories, distance

- Snapshot: cmd **29** — `ts6, steps u32, kcal u16, distance_m u16`; pushed on
  connect and on demand.
- History: cmd **33** with `day` (0 = today, 1 = yesterday …) → items of 16 B
  `ts6, duration_s u16, steps u32, kcal u16, distance u16`, `FF`-filled item
  = end; terminator **42** with the day's 00:00.

## Sleep

cmd **34** with `day` → items of 8 B: `ts6 bucket-end, quality u8, motion u8`,
**one bucket per 300 s**; terminator **43**. Quality codes observed: `0` with
motion `2` while on the charger; daytime stillness shows up as `quality 2`
runs — the stage mapping is *provisional* until a real night is compared with
LoraFit's rendering. The platform ignores sessions under 10 minutes.

!!! warning "Cradle artefact"
    With `charging = 1` the ring keeps filling sleep buckets. Day-0 sleep
    pulled while charging becomes "tonight's night" — skip it. The bridge does.

## Health records

cmd **36** with `day` → items of 14 B:

```
ts6            local seconds
hr u8          bpm
spo2 u8        %
temp i16       tenths of °C
u32            ignored by LoraFit
```

terminator **45**. Records appear after each live HR measurement and on the
ring's own auto-HR schedule (cmd 30, default every 5 min 00:00–23:59). On the
charger they contain the cradle: HR 80–103, 31 °C — the bridge tags those
samples `charging` so the platform down-weights them.

## The day-history dance

```
→ 33 day     ← 33 items… ← 42 ts6(day 00:00)
→ 34 day     ← 34 items… ← 43 ts6           (today: items may come with NO 43 → idle-close 3 s)
→ 36 day     ← 36 items… ← 45 ts6
```

Wait for each terminator before the next request; pacing alone (300–500 ms)
once lost a `43`. An empty day is just the terminator.

## Sample contract (what leaves the driver)

Every decoded value becomes one row for tiny's `/api/health/ingest`:

```json
{"ts": "2026-09-19T15:51:40Z", "metric": "heart_rate", "value": 85, "unit": "bpm",
 "source": "jy-ring", "device": {"name": "JY-Y3-011A"}, "raw": "0b …"}
```

Metrics: `heart_rate` bpm · `spo2` % · `temperature` °C · `steps` · `calories`
kcal · `distance` m · `sleep_stage` · `battery` % · `charging` bool · `button`
event. `raw` is printable ASCII ≤ 128 chars. Details: [tiny → health](../tiny/health.md).
