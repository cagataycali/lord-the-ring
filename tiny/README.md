# tiny integration

`use_ring.mjs` — a tiny local tool (drop into `~/.tiny/tools/`, then `use_tools reload`). It shells out to
`ring-cli` (this repo, `.venv/bin/ring-cli`) and passes its JSON through, so tiny can say
"check my ring's battery" / "measure my heart rate for 30 s" / "find my ring". `family: "sy15"` (or a ring name
starting with `SY15`) routes to `ring-cli sy15 …` for the RWfit SY15-B.

| env | default |
|---|---|
| `RING_CWD` | `~/lord-the-ring` — the checkout, with `python3 -m venv .venv && .venv/bin/pip install -e .` done |
| `RING_CLI` | `$RING_CWD/.venv/bin/ring-cli` |
| `RING_EVIDENCE` / `RING_SY15_EVIDENCE` | `~/.tiny/ring/evidence.jsonl` / `~/.tiny/ring/sy15.jsonl` |
| `RING_SY15_ADDRESS` | comma list of CoreBluetooth UUIDs to treat as SY15 when no name is given |

An empty `scan` is normal while the ring is held by another central (a JY ring holds ONE central — LoraFit, the
tiny app, or a running `ring-cli bridge`).

Fleet endpoint on tiny.technology: see [../docs/ENDPOINT.md](../docs/ENDPOINT.md).
