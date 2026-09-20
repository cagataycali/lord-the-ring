---
title: "Lanes"
description: "How the work was organised: parallel agent lanes, their coordination files, and where their ledgers live."
for: "archaeologists — how the work was organised"
---

# The lanes

!!! tldr "In 10 seconds"
    Protocol, driver, capture toolkit and the tiny health platform were built on **2026-09-19** by tiny agents working
    in parallel **lanes**, each in its own git worktree, coordinating through inbox files and a radio lock
    ("RING2 MINE / BACK") because the ring holds one BLE central. Their ledgers are kept verbatim.

| lane | scope | ledger |
|---|---|---|
| **S** — static | LoraFit APK decompile → PROTOCOL v1, first frame codec | branch `archive/lane-s-static` |
| **DYN** — dynamic | Pixel HCI snoop of LoraFit ↔ ring, btsnoop decoder | [Capture ledger](LIVE-CAPTURE.md), `captures/` |
| **R** — driver | `ring/` package, `ring-cli`, bridge, audio path, evidence | [Lane R status](STATUS-R.md), `evidence/` |
| **H** — health platform | tiny worker `/health/*`, web `/health`, iOS/Android gateways, agent tools | [tiny](../tiny/index.md) |
| **TAKEOVER** | every LoraFit feature into tiny | [Takeover matrix](../tiny/takeover.md) |
| **DOCS** | this site, README, community files | — |

The etiquette that made it work is now [AGENTS.md](https://github.com/cagataycali/lord-the-ring/blob/main/AGENTS.md).
