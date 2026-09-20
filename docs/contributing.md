---
description: "How to contribute: proof tags, evidence files, the 3-minute docs budget."
for: "contributors"
---

# Contributing

!!! tldr "In 10 seconds"
    Every protocol claim carries a proof tag and an `evidence/*.jsonl` line. Never add a verb that sends 39, 67 or
    anything on `FEF5`. Docs have a **budget**: ≤ 750 visible words per page (3 minutes), ≤ 7 500 for the whole site,
    a TL;DR box on every page — `make budget` tells you where you stand.

## The docs budget

Every page promises to be **readable in three minutes**. `tools/docs_scan_budget.py` counts the words a reader sees
without clicking (code blocks, HTML and the bodies of collapsed `??? ` boxes are free; their summary lines count) and
CI fails when a nav page exceeds 750 (= 3 min at 250 wpm), the site exceeds 7 500, or a page lacks a
`!!! tldr "In 10 seconds"` box under its H1. Put reference material in `??? note "…"` boxes; keep tables over prose; the reading-time badge under each
title comes from the same count.

??? note "CONTRIBUTING.md — process, tests, proof tags"

    --8<-- "CONTRIBUTING.md"
