---
description: "The ring's microphone: 4-tap voice memos on flash, the 0x34 pull, live streaming modes, and the Opus packet layout."
---

# Audio

The ring has a microphone and 128 KB of flash. Tap it four times and it
records a **voice memo** to flash; the phone later pulls the file. It can also
**stream** the mic live while a phone runs translation or a chat model. In
both cases the ring is only mic + storage — every byte of intelligence is on
the other side of the link. Codec: **Opus, 16 kHz mono, 20 ms frames, fixed
40 bytes** (16 kbps CBR, TOC byte `0xB8` on every frame).

## Audio state (cmd 0x2F)

`→ 2F 00 00` → `← 2F state ext`

| state | meaning |
|---|---|
| `0x00` | idle |
| `0x10` | recording (a memo is being dictated — do **not** pull now) |
| `0x40` | recording to flash after an online-record request that could not stream |

The APK maps state bits through `controlAudioMode` and the audio coordinator
(`sa0`); `0x40` → `onOfflineRecordingCompleted`. `ring-cli audio-state` also
reads the file count.

## Pulling a memo **[LIVE]**

```
→ 2F 00 00            state must not be recording
→ 3D                  ← 3D count u16            files waiting
→ 40                  stopOfflineRecordTransfer  (LoraFit sends it 1 s before the pull)
→ 34                  getOfflineAudioData
← 34 × N              packets: header total=N, index=1…N; payload 486 B
← 36 remaining u16    the ring says "upload complete, this many files remain"
→ 36 remaining        echo it → the ring deletes the file; 3D now says count−1
```

A 6-minute memo was 1522 packets. Not echoing `0x36` keeps the file
(`ring-cli audio-pull --no-clear`).

## Packet payload — all three audio commands

```
u32 LE   ring clock at recording START, then +1 per packet (a counter, not a timestamp)
u16      0000
12 ×     40-byte Opus frame  (12 × 20 ms = 240 ms of audio per packet)
```

Packets are **never glued** by the transport — each carries its own header.
Duration = `packets × 0.24 s`; verified against the muxed file to the frame.

## Muxing

`ring/audio.py` writes the frames as **Ogg Opus** in pure Python (OpusHead,
OpusTags, one page per packet, correct granule positions); `ffmpeg -i memo.opus
memo.wav` gives 16 kHz PCM. Zero frames writes nothing and says so.

## Live modes (cmd 0x30)

`→ 30 mode 00` → `← 30 action final_state`

| mode | LoraFit screen | frames |
|---|---|---|
| 0 | stop | — |
| 1 | online recording | `0x32` / `0x33` stream while worn |
| 2 | AI dialog | same stream; phone does the model |

!!! note "On the charger"
    Mode 1 is acknowledged but nothing streams — instead the ring starts an
    **offline recording to flash** (state `0x40`) that ran 6 minutes for an
    8-second request. The microphone *is* live in the cradle (the file had
    content); what is gated is streaming. Test live audio worn.

## Where memos go

`ring-cli audio-pull` → `captures/memo.opus` (+ `.wav`) → `ring-cli audio-post`
→ `POST /api/health/media` on tiny → an inbox item `ring_memo` with the audio
attached, transcribed server-side. The bridge does all three and only asks the
ring to delete after the upload is acknowledged (sha256-deduped).
[tiny → memos](../tiny/memos.md).
