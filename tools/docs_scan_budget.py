#!/usr/bin/env python3
"""The 3-minute budget: how many words a reader actually sees on each docs page.

    python3 tools/docs_scan_budget.py            # table + PASS/FAIL (exit 1 on FAIL)
    python3 tools/docs_scan_budget.py --json     # machine-readable

"Visible prose" = the words of a page after removing front matter, code fences, HTML tags and the bodies of
collapsed `??? ` details blocks (they are one click away, not on the scan path). `!!!` admonitions, `???+` open
details and tabbed content count in full. `--8<--` snippets are resolved (docs/, then repo root) and counted.

Rules (also enforced in CI before `mkdocs build`):
  * every nav page (except the landing) opens with a `!!! tldr` / `!!! abstract` block  — the "In 10 seconds" box
  * no nav page has more than PAGE_MAX visible words
  * the sum over all nav pages is at most SITE_MAX visible words  — that IS the "3 minutes to scan" promise

The same counting function drives the "· N min read" badge (docs/hooks/reading_time.py), so the badge and the
budget can never disagree.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
PAGE_MAX = 900
SITE_MAX = 6000
WPM = 250
NO_TLDR_OK = {"index.md"}  # the landing is a template, not prose

_FENCE = re.compile(r"^(\s*)(```|~~~)")
_FRONT = re.compile(r"\A---\n.*?\n---\n", re.S)
_TAG = re.compile(r"<[^>]+>")
_SNIPPET = re.compile(r'^\s*-{2}8<-{2}\s*"([^"]+)"\s*$')
_WORD = re.compile(r"[A-Za-z0-9\u00C0-\u024F\u0400-\u04FF][\w'’\-.]*", re.U)


def resolve_snippet(name: str) -> str:
    for base in (DOCS, ROOT):
        p = base / name
        # exact (case-sensitive) name match: on macOS docs/changelog.md would otherwise "find" itself as CHANGELOG.md
        if p.exists() and p.name in {x.name for x in p.parent.iterdir()}:
            return p.read_text(encoding="utf-8")
    return ""


def visible_text(markdown: str, *, depth: int = 0) -> str:
    """Return only the prose a reader sees without clicking anything."""
    md = _FRONT.sub("", markdown, count=1)
    out: list[str] = []
    in_fence: str | None = None
    collapsed_indent: int | None = None  # inside a `??? ` block: skip lines indented deeper than its header
    for line in md.splitlines():
        m = _SNIPPET.match(line)
        if m and depth < 3:
            out.append(visible_text(resolve_snippet(m.group(1)), depth=depth + 1))
            continue
        f = _FENCE.match(line)
        if in_fence:
            if f and f.group(2) == in_fence:
                in_fence = None
            continue
        if f:
            in_fence = f.group(2)
            continue
        stripped = line.lstrip(" ")
        indent = len(line) - len(stripped)
        if collapsed_indent is not None:
            if stripped == "" or indent > collapsed_indent:
                continue  # still inside the collapsed body
            collapsed_indent = None
        if stripped.startswith("??? "):  # `???+` (open by default) is visible and counts in full
            collapsed_indent = indent
            continue  # the summary line itself is a heading of a closed box, not prose
        out.append(line)
    text = "\n".join(out)
    text = _TAG.sub(" ", text)
    return text


def count_words(markdown: str) -> int:
    return len(_WORD.findall(visible_text(markdown)))


def reading_time(words: int) -> str:
    mins = max(1, -(-words // WPM))
    return f"{mins} min read"


def has_tldr(markdown: str) -> bool:
    return re.search(r'^!!!\s+(tldr|abstract|summary)\b', markdown, re.M) is not None


def nav_pages() -> list[str]:
    """Every page path in mkdocs.yml nav, in order. Ignores the yaml python tags mkdocs-material needs."""
    import yaml

    class Loose(yaml.SafeLoader):
        pass

    Loose.add_multi_constructor("tag:yaml.org,2002:python/", lambda loader, suffix, node: None)
    cfg = yaml.load((ROOT / "mkdocs.yml").read_text(encoding="utf-8"), Loader=Loose)
    pages: list[str] = []

    def walk(node):
        if isinstance(node, str):
            pages.append(node)
        elif isinstance(node, list):
            for x in node:
                walk(x)
        elif isinstance(node, dict):
            for v in node.values():
                walk(v)

    walk(cfg.get("nav", []))
    return pages


def audit() -> tuple[list[dict], list[str]]:
    rows, problems = [], []
    for rel in nav_pages():
        p = DOCS / rel
        md = p.read_text(encoding="utf-8") if p.exists() else ""
        words = count_words(md)
        tldr = has_tldr(md)
        rows.append(dict(page=rel, words=words, tldr=tldr, read=reading_time(words)))
        if not p.exists():
            problems.append(f"{rel}: missing")
        if words > PAGE_MAX:
            problems.append(f"{rel}: {words} visible words > {PAGE_MAX} — collapse reference material into `??? note`")
        if not tldr and rel not in NO_TLDR_OK:
            problems.append(f"{rel}: no `!!! tldr` block after the H1")
    total = sum(r["words"] for r in rows)
    if total > SITE_MAX:
        problems.append(f"site: {total} visible words > {SITE_MAX} — the 3-minute budget")
    return rows, problems


def main(argv: list[str]) -> int:
    rows, problems = audit()
    total = sum(r["words"] for r in rows)
    if "--json" in argv:
        print(json.dumps(dict(pages=rows, total=total, page_max=PAGE_MAX, site_max=SITE_MAX, problems=problems), indent=1))
    else:
        w = max(len(r["page"]) for r in rows)
        for r in rows:
            flag = "  " if r["words"] <= PAGE_MAX else "!!"
            print(f"{flag} {r['page']:<{w}}  {r['words']:>5}  {'tldr' if r['tldr'] else '----'}  {r['read']}")
        print(f"\n{len(rows)} nav pages · {total} visible words (budget {SITE_MAX}) · {reading_time(total)} at {WPM} wpm")
        for p in problems:
            print("FAIL", p)
        print("PASS — the whole site scans in one sitting" if not problems else f"FAIL — {len(problems)} problem(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
