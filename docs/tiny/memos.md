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

The worker transcribes server-side and saves the text on the memo; the agent's
`health_memos` view lists memos with transcripts. Two things to know from real
memos:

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

## What the agent does with them

*"What did I note on the ring this morning?"* → `health_memos` → the
transcript. *"Pull my memos"* → `ring_command memo_pull` → the phone claims it,
runs the 0x34 pull, posts the file, reports `{memos: [...], remaining}`.
Memos are ordinary inbox items, so they can be forwarded, summarised or turned
into calendar events like any other message.
