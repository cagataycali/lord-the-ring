# tiny integration

`use_ring.mjs` — a tiny local tool (drop into `~/.tiny/tools/`, then `use_tools reload`). It shells out to
`ring-cli` (this repo, `.venv/bin/ring-cli`) and passes its JSON through, so tiny can say
"check my ring's battery" / "measure my heart rate for 30 s" / "find my ring".

Env: `RING_CLI` (default `~/lord-the-ring-lane/.venv/bin/ring-cli`), `RING_CWD`, `RING_EVIDENCE` (JSONL).
Proven 2026-09-19: `use_ring scan` from the agent → `{ok:true, data:[]}` while the ring was held by another
central (the ring holds ONE central; an empty scan means it is connected elsewhere — LoraFit or another lane).

Endpoint enrolment on tiny.technology (later, pattern = cagataycali/q-the-brain, raspberry-the-pi): a small
daemon (`ring/serve.py`, TODO) exposing the same verbs over HTTP + the fleet device token, registered as an
`endpoint` device so any surface (iOS, web, voice) can ask the ring. Not enrolled yet on purpose.
