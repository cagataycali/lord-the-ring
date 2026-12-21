# AGENTS.md — for the agent reading this repository

You are looking at **lord-the-ring**: the reverse-engineered protocol and the
Python driver for a family of cheap BLE smart rings (SR116 / JY-Y3, sold with
the LoraFit app, HR3918 optical sensor, Dialog DA14xxx radio). The ring is a
dumb sensor with a microphone; the intelligence is the owner's
[tiny.technology](https://tiny.technology) agent. This repo is the wire between
the two. Where this file conflicts with the tree, the tree wins — then fix this file.

## 1. Orientation in 60 seconds

```
ring/            the driver (python 3.11+, bleak) — JY family below; sy15.py + sy15_codec.py = RWfit SY15-B
  codec.py         frame codec: FE FC | cmd | total | index | len | payload (u16 LE); Cmd enum; decoders
  commands.py      LoraFit's request sequences (handshake, history, HR, audio)
  transport.py     bleak client; on macOS attaches to the system-held bonded link (no scan)
  audio.py         0x34 memo stream → Ogg Opus (pure python) → .wav via ffmpeg
  export.py        normalise samples → POST /api/health/ingest + /api/health/media (device token)
  bridge.py        long-running daemon (pidfile, pause-file handover, reconnect)
  cli.py           `ring-cli` (typer) — every verb is one command here
tests/           codec/export unit tests — no ring needed, run them always
docs/            mkdocs-material site. docs/protocol/ is THE contract. docs/dev/ is lane history.
tools/           HCI-snoop capture on a Pixel, btsnoop → ATT JSONL, scanner, launchd installer
evidence/        JSONL: request/response hex + decoded values that back a claim in docs/protocol
captures/        decoded HCI snoops of the vendor app (*.att.jsonl = proof), GATT dump. Raw *.log, *.opus/*.wav are git-ignored
tiny/            use_ring.mjs — the local agent tool that shells out to ring-cli
apk/             git-ignored: your local LoraFit APK + decompile (`adb shell pm path com.wq.lorafit`)
```

The protocol facts you will reach for most: service `56FF`, write `33F3`,
notify `33F4`, MTU 512, **no authentication**, timestamps are *local* seconds,
writes paced ≥300 ms, heartbeat `0x3E` every 2 s, history terminators
`42/43/45`, memo stream `0x34` (12 × 40 B Opus frames per packet).
Full table: `docs/protocol/commands.md`.

## 2. Radio policy — read before touching a ring

- **The ring holds one central.** If a phone (LoraFit or the tiny app) is
  connected, the ring does not advertise and every scan is empty. An empty scan
  means "someone else has it", not "broken".
- **macOS bonds the ring as a "Mouse".** The ring advertises HID `0x1812` and
  asks for SMP security; within minutes of any Mac session `bluetoothd` bonds
  it and holds the link. `ring.transport.system_connected_rings()` turns that
  into the fastest transport (attach in ~10 ms). To hand the ring back to a
  phone: System Settings → Bluetooth → ⓘ → *Forget This Device* — `blueutil`
  cannot remove LE bonds (and may hang).
- **After any disconnect the ring is silent ~8–40 s.** Scan before connect;
  retry, do not hammer.
- **Never** send cmd 39 (`deviceOperation`: reboot / factory reset), cmd 67
  (unbind) or anything on the SUOTA service `FEF5`. Never read BAS `2A19`
  when you want to avoid the macOS bond.
- **Cradle artefacts.** On the charger the ring reports HR/temp from the
  cradle and bogus day-0 sleep; the bridge tags those `charging`. Live vitals
  need a finger.
- One `ring-cli bridge` per host (pidfile `~/.tiny/ring/bridge.pid`). To
  borrow the ring: `touch ~/.tiny/ring/pause`, work, `rm` it.

## 3. Working here

- `make install test lint docs` must stay green. `mkdocs build --strict`
  fails on any `.md` under `docs/` that is not in `mkdocs.yml` nav.
- Every protocol statement carries `[APK]`, `[CAPTURE]` or `[LIVE]` and, for
  LIVE, a JSONL line in `evidence/`. `[APK]` cites class · method; decompiled
  vendor code is never committed. Unproven = *inferred*, in italics.
- Docs budget is CI: ≤ 750 visible words per page, ≤ max(7 500, 250 × pages)
  site-wide (8 250 with 33 pages — and the site sits at ~8 245), TL;DR box first
  (`tools/docs_scan_budget.py`, `make budget`). Depth goes in `??? note`
  boxes — collapsed bodies are free. Not in nav? add it or `mkdocs` fails.
  The budget counts markdown source; text rendered by a template
  (`docs/overrides/*.html`, except the landing) or by JS is free — that is how
  the footer strip, the ring anatomy and the reading badges exist.
- Docs design (the docs must keep matching the cinematic landing):
  tokens live in `docs/stylesheets/ring.css` `:root` — `--ember*` for marks
  and accents, `--accent-ink` for text-on-paper (teal `--accent` is 3.4:1),
  `--ink-*` / `--paper` / `--hairline` / `--line` / `--ease` / `--fast` /
  `--slow` — reuse them, never hard-code a colour. `landing.css` belongs to the
  landing lane. Enhancers are in `docs/js/docs/docs.js` and are opt-in by
  markup: `<div class="cards" markdown>` around a table → card grid;
  `1. ` `2. ` h2 titles → numbered steps; `<figure class="anatomy" data-anatomy=…>`
  → ring hotspots (data in `ANATOMY`); `code.frame` → decoded frame chip; the
  commands page gets its filter + `#cmd-<dec>` deep links. Motion is transform
  ONLY (an opacity fade fails axe/Lighthouse contrast on the blended colour) and
  respects `prefers-reduced-motion`. Before every push: `mkdocs build --strict`,
  `make budget`, and axe at 1440/390 in light AND dark — 0 content violations;
  Material's own `landmark-unique` nits are the only accepted residue. Verify
  by looking: take the screenshot, open it, then decide.
- New `ring-cli` verb → docstring in `ring/cli.py` → `python3 tools/gen_cli_docs.py`
  (CI runs `--check`) + line in `CHANGELOG.md`.
- Secrets never enter the tree: device tokens live in `~/.tiny/device.json`;
  voice memos, raw btsnoop `.log` files (phone↔ring LE key + every nearby
  advertiser) and the CLI's default `evidence/raw.jsonl` stay local (all
  ignored). Strip EXIF/GPS from photos. The only identifiers allowed in docs are
  the ring names printed on their boxes.
- Agents may work this repo in parallel git worktrees. `git pull --rebase`
  before every push; small commits (`docs: …`, `driver: …`, `chore: …`);
  never rewrite files another in-flight branch owns — say so in its PR instead.

## 4. The tiny side

The ring becomes a health device on tiny.technology through a **gateway**: the
tiny iOS/Android app (BLE in the pocket) or this driver's `bridge` on a Mac.
Both post the same sample contract to `/api/health/ingest`; voice memos go to
`/api/health/media` and land in the owner's inbox as `ring_memo`. The agent
reads them with `health_summary` / `health_query`. Details: `docs/tiny/`.
