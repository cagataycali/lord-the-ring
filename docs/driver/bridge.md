# The bridge daemon

`ring-cli bridge` keeps one BLE session open and turns the ring into a tiny health device from a desk machine (a Mac today; a Pi via the launchd/systemd installer in `tools/`). In daily use the phone gateway does this job — the bridge is for a ring that lives near a computer, and the reference for anyone porting the gateway.

```
connect → handshake (time, app-info, auto-HR every 5 min, features, info, battery)
        → history sync (steps / sleep / HR+SpO2+temp records for --days)
        → memo sync   (0x3D count → 0x40/0x34 pull → POST /api/health/media → ring clears)
        → live listen (cmd 11 HR, 6 battery, 24 SpO2, 21 temp, 40 button, 29 steps)
        → flush every --flush-s to POST /api/health/ingest; resync every --resync-s; auto-reconnect
```

Behaviour worth knowing:

- **One bridge only.** `~/.tiny/ring/bridge.pid` names the live process; a second `ring-cli bridge` refuses to start
  (two bridges = every sample posted twice — it happened). Kill the **python** process, not a shell wrapper.
- **Sharing the ring with another agent — do not kill the bridge.** `touch ~/.tiny/ring/pause` → the bridge flushes and
  disconnects within ~1 s, then waits; `rm ~/.tiny/ring/pause` → it reconnects. 
- On macOS a ring **bonded to this Mac** is usually already connected by the system; the transport attaches to that
  CBPeripheral first and scans only as a fallback. Several processes can share the link — notifications fan out to
  every subscriber — so quick CLI reads work while the bridge runs.
- **Charging = in the cradle.** While `charging=1` the bridge skips day-0 sleep buckets (cradle time would become tonight's
  night) and debounces battery posts to one per 5 min unless the level/state changes.
- **Recording guard.** Memo sync first reads `0x2F` audio state and skips while any recording is in progress, so it never
  cuts a memo the owner is dictating. Pulled memos are written to `~/.tiny/ring/private/memos/memo-<utc>.opus` **before**
  the ring is asked to delete its copy; a `.posted.json` marker means tiny has it (server dedupes by sha256).
- Failed ingest posts (5xx / network) queue to a fallback jsonl; 4xx are dropped with the reason logged.

Logs: `~/.tiny/ring/bridge.err.log` (human lines), `~/.tiny/ring/bridge.jsonl` (every frame, hex + decoded).


## Run it

```sh
ring-cli bridge -a <uuid|mac> --days 2 --flush-s 60 --evidence ~/.tiny/ring/bridge.jsonl
```

Credentials: the host's tiny fleet device token in `~/.tiny/device.json` (`{"deviceId", "token"}`), created when the
machine is enrolled with `npx tiny-tech`. Both doors (`/api/health/ingest`, `/api/health/media`) take that pair in the
JSON body — no session cookie. Set a real `User-Agent`; the platform rejects Python's default one.

`tools/launchd-bridge.sh` installs it as a macOS LaunchAgent; the same command in a systemd unit works on a Pi.
