# Enrolling the ring as a tiny endpoint device (plan — NOT enrolled yet)

The ring itself cannot speak HTTP; a **gateway** near it does (this Mac mini today, later a Pi or the phone).
Pattern copied from `cagataycali/q-the-brain` and `cagataycali/raspberry-the-pi` (see tinyai-id `docs/BODIES.md`):
an *endpoint* device is just a D1 row `{kind:"endpoint", platform, url, capabilities}` plus a tiny HTTP daemon at `url`
that the worker's `use_device` actions call. The phone/web panels authenticate **directly** against `url` with a
long-lived service token; the fleet row never carries the secret.

## 1. Gateway daemon (`ring/serve.py`, TODO — lane R owns `ring/`)
Long-lived process holding the single BLE central (bleak) so connections persist between calls:

| route | auth | body → reply |
|---|---|---|
| `GET /api/health` | public | `{ok, ring:{name, address, connected, rssi}, gateway:{host, uptime}}` |
| `GET /api/telemetry` | Bearer RING_TOKEN | flat: `battery_percent, charging, steps, calories, distance, last_hr, last_spo2, skin_temp, firmware, ts` — this is the route the worker's `telemetry` action is hard-wired to |
| `POST /api/control/find` `{mode}` | Bearer | vibrate/LED (cmd 0x04) |
| `POST /api/control/hr` `{seconds}` | Bearer | cmd 0x07 → 0x0B stream → 0x08; replies samples[] |
| `POST /api/control/spo2` / `temp` | Bearer | cmd 0x17/0x14 |
| `POST /api/control/sync` `{days}` | Bearer | history (0x21/0x22/0x24) → CONTRACT §1 samples, also POSTed to `/api/health/ingest` |
| `POST /api/control/settime` | Bearer | cmd 0x01 |
| `POST /api/chat` `{text}` | Bearer | optional: local agent with the ring tools (q/pi have it; not needed for v1) |
| `GET /api/events` | Bearer | SSE: button taps, auto-measurements, recording start/stop (from `listen`) |

Rate-limit writes (5/s) like Reachy; never expose OTA/SUOTA (`fef5`) over HTTP.
Token: `~/.ring/token` (0600), same pattern as `~/.rpi/token` / Q. Run under launchd on the Mac
(`technology.tiny.ring`) or systemd on a Pi; bind `127.0.0.1` and publish through a cloudflared tunnel
(`ring.cagatay.my`) exactly like `pi.cagatay.my`.

## 2. Register the endpoint (owner session bearer; do this only when §1 is live)
```bash
TOKEN=$(jq -r .token ~/.tiny/credentials.json)
curl -sS https://tiny.technology/api/devices -H "Authorization: Bearer $TOKEN" -H 'content-type: application/json' -d '{
  "name": "lord-the-ring", "kind": "endpoint", "platform": "lord-the-ring",
  "url": "https://ring.cagatay.my",
  "capabilities": ["telemetry","find","hr","spo2","temp","sync","settime","events"]
}'
```
Then `use_device list` must show `lord-the-ring [endpoint/lord-the-ring]` with `online:null` until first invoke, and
`use_device invoke … "battery"` → the worker hits `/api/telemetry`.

## 3. Panels
- iOS `BodyLive.swift` picks a panel by `platform`/`capabilities`; add a `RingPanel` (battery ring, last HR, buttons
  Find / Measure / Sync) — mirror `QBrain`/`RaspberryPi` panels. Lane H's `RingGateway.swift` (CoreBluetooth) is the
  phone-side alternative that talks BLE directly when the phone is the gateway.
- Web `/devices` EndpointPanel already renders telemetry key/values generically.

## 4. Health data path
Samples do **not** go through the endpoint route; the gateway posts them to lane H's
`POST /api/health/ingest {deviceId, token, samples[], device{ble_address,name,kind:"sr116",firmware}}` (CONTRACT §1/§3)
with this Mac's fleet device credentials. `ring/export.py` already produces that shape.

## Today (2026-09-19)
Local only: `~/.tiny/tools/use_ring.mjs` → `ring-cli` → bleak. Proven from the tiny agent: `battery` (100 %, charging),
`find` (mode 1 accepted). Constraint that shapes everything above: **the ring holds exactly one central** — while
LoraFit on a phone is connected, no gateway can reach it; the gateway must *be* the phone or the phone must let go.
