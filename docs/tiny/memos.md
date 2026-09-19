---
description: "Voice memos from the ring to your inbox: the media door, storage, transcription and what the agent can do with them."
---

# Voice memos

Four taps on the ring, a sentence, four taps. Minutes later the memo is in
your tiny inbox as audio with a transcript — pulled by your phone or your
Mac, stored in your account, heard by nobody else.

## The door

`POST /api/health/media` — device-token auth, like ingest:

```json
{"deviceId": "…", "token": "…",
 "kind": "audio_note", "mime": "audio/ogg",
 "started_at": "2026-09-19T15:51:40Z", "duration_s": 365.3,
 "device": {"name": "JY-Y3-011A"},
 "data_base64": "T2dnUwAC…"}
```

- ≤ 8 MB per file; sha256 **dedupe** — posting the same memo twice returns the
  first id (`200`, not a duplicate row), which is what lets a gateway retry safely.
- Stored in R2 under the owner; an **inbox item** `ring_memo` is created with
  `attachments[{url, media_id, duration_s}]`, plus a push/event.
- Owner routes: `GET /api/health/media` (list), `GET /api/health/media/:id`
  (streams inline), `PATCH` `{transcript}`, `DELETE`.

## Transcription

The worker transcribes **at ingest** (≤ 25 s budget, OpenAI speech-to-text) and
saves the text on the memo before anything else happens: the push notification
body is the first line of what you said, the inbox item carries the full
transcript, and `POST /api/health/media` answers with `transcript` so a
gateway can show it immediately. If transcription fails the memo is still
stored and `health_memos transcribe` retries later. Two things to know from
real memos:

- The ring may **keep recording long after you stop talking** — a 6-minute
  file held ~30 s of speech. Duration is not content.
- A local Whisper pass on a Mac once called a real memo "no speech"; the
  server transcription found the words. Trust the server, or check
  `compression_ratio` / `no_speech_prob` before believing "empty".

## From the driver

```sh
ring-cli audio-pull                     # ring → captures/memo.opus (+ .wav), then 0x36 delete
ring-cli audio-post captures/memo.opus  # → /api/health/media → inbox
```

The bridge does both and only echoes `0x36` after a 2xx; `.posted.json`
markers next to each file record the media id.

## Talking to your tiny through the ring

A memo **is a message to your tiny**. Right after transcription the worker
enqueues a one-shot agent job (`ring-memo-<sha>`, your first tiny, idempotent
per memo) whose prompt is the words you said, with the rule "act on it exactly
as if the owner typed it, reply in one or two sentences". The job runs within a
minute through the same runner as scheduled jobs — full tool set: calendar,
reminders, memory, devices, sites, health — and its reply is pushed to your
phone (`✅ 🎙 ring memo 17:45: …`).

Proven on production 2026-09-19: spoken *"What is the battery level of my
silver ring right now?"* → push **"Your silver ring is at 99% battery."** 28 s
after the file arrived.

Turn it off with `health_alert_rules {memo_agent: false}` (or
`PUT /api/health/rules {"memo_agent": false}`) — memos then stay plain inbox
notes. Memos that transcribe to nothing (charger rumble) never start a job.

## The button as a hotkey

Taps arrive as `button` samples (cmd 40). Every tap logs a `ring_button` event;
set a standing instruction and the tap becomes a hotkey for your tiny:

```
health_alert_rules {button_prompt: "tell me my next meeting"}
```

Each tap then runs one agent turn (`ring-button-<sha>`, idempotent per tap) and
the one-line reply is pushed. Proven on production with a synthetic tap:
*"Your Black ring is at 100% battery, and you've taken 0 steps today."*
`button_prompt: null` turns it back into a plain event.

## What else the agent does with them

*"What did I note on the ring this morning?"* → `health_memos` → the
transcript. *"Pull my memos"* → `ring_command memo_pull` → the phone claims it,
runs the 0x34 pull, posts the file, reports `{memos: [...], remaining}`.
Memos are ordinary inbox items, so they can be forwarded, summarised or turned
into calendar events like any other message.
