# Contributing

## Toolchain

- Python **3.11+**, a Bluetooth LE adapter, and one ring. macOS (CoreBluetooth)
  and Linux (BlueZ) are the tested hosts via [bleak](https://github.com/hbldh/bleak).
- `ffmpeg` is optional — it turns pulled `.opus` memos into `.wav`.

```sh
python3 -m venv .venv && . .venv/bin/activate
make install            # pip install -e ".[dev,docs]"
make test lint          # pytest + ruff
make docs               # mkdocs build --strict
```

## Where things live

| path | what |
|---|---|
| `ring/` | the driver: `transport` (bleak, macOS attach-to-bonded), `codec` (frames), `commands` (LoraFit sequences), `audio` (Opus mux), `export` (→ tiny), `bridge` (daemon), `cli` |
| `tests/` | codec/export unit tests — no ring needed |
| `docs/` | the site (mkdocs-material). `docs/protocol/` is the contract; `docs/dev/` is lane history |
| `tools/` | capture helpers (Pixel HCI snoop, btsnoop → ATT JSONL, scanner) |
| `evidence/`, `captures/` | raw bytes that prove a claim in the docs |

## Protocol changes

Every statement in `docs/protocol/` has a source tag: `[APK]` (decompiled
LoraFit), `[CAPTURE]` (HCI snoop of the vendor app) or `[LIVE]` (this driver
against a ring, with the JSONL line in `evidence/`). A new command needs at
least one of those and a row in the commands table. Guesses are labelled
*inferred* until proven.

## Pull requests

- One change per PR, small enough to review in ten minutes. Say what and why.
- `make test lint docs` green. A new `ring-cli` command gets a row in
  `docs/driver/cli.md` and a line in `CHANGELOG.md`.
- No tokens, no phone MACs, no audio, no owner health values in the tree —
  `.gitignore` covers `captures/*.opus|wav`, `evidence/audio.jsonl`, `apk/`.
- Never send `deviceOperation` (reboot / factory reset) or touch the SUOTA
  service to a ring you do not own.
- Less code is more code. Deleting is a contribution.
