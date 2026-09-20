#!/usr/bin/env python3
"""The 3-minute budget: how many words a reader actually sees on each docs page.

    python3 tools/docs_scan_budget.py            # table + PASS/FAIL (exit 1 on FAIL)
    python3 tools/docs_scan_budget.py --json     # machine-readable

"Visible prose" = the words of a page after removing front matter, code fences, HTML tags and the bodies of
collapsed `??? ` details blocks (their summary line counts; the body is one click away, not on the scan path). `!!!` admonitions, `???+` open
details and tabbed content count in full. `--8<--` snippets are resolved (docs/, then repo root) and counted.

Rules (also enforced in CI before `mkdocs build`):
  * every nav page (except the landing) opens with a `!!! tldr` / `!!! abstract` block  — the "In 10 seconds" box
  * no nav page has more than PAGE_MAX visible words  — 750 words = 3 minutes at 250 wpm: THE promise, per page
  * the sum over all nav pages is at most max(SITE_BASE, SITE_PER_PAGE × pages) visible words — a growth guard: one sitting, one minute per page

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
PAGE_MAX = 750   # 3 minutes at 250 wpm — THE promise, per page
SITE_BASE = 7500  # growth guard floor: the whole site stays a single sitting (~30 min)
SITE_PER_PAGE = 250  # …and averages one minute per nav page as the site grows
WPM = 250
NO_TLDR_OK = {"index.md"}  # the landing is a template, not prose

_FENCE = re.compile(r"^(\s*)(```|~~~)")
_FRAME = re.compile(r"^\s*`(?:[0-9A-Fa-f]{2}\s*)+`\{\.frame[^}]*\}\s*$")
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
        if _FRAME.match(line):  # a `FE FC …`{.frame} byte diagram is a figure, like a fence — not prose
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
                continue  # still inside the collapsed body (snippets included there stay hidden too)
            collapsed_indent = None
        m = _SNIPPET.match(line)
        if m and depth < 3:
            out.append(visible_text(resolve_snippet(m.group(1)), depth=depth + 1))
            continue
        if stripped.startswith("??? "):  # `???+` (open by default) is visible and counts in full
            collapsed_indent = indent
            m = re.search(r'"([^"]*)"', stripped)
            if m:
                out.append(m.group(1))  # the summary line IS visible — it is what the reader scans
            continue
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


_LANDING_BLOCK = re.compile(r"{% block (?:hero|content) %}(.*?){% endblock %}", re.S)
_JINJA = re.compile(r"{#.*?#}|{%.*?%}|{{.*?}}", re.S)  # comments are not visible either


def landing_words(template: str) -> int:
    """A template-rendered page (docs/overrides/<template>) has its prose in HTML — count that text too."""
    tpl = DOCS / "overrides" / template
    if not tpl.exists():
        return 0
    src = tpl.read_text(encoding="utf-8")
    blocks = [m for m in _LANDING_BLOCK.findall(src) if m.strip()] or [src]
    text = re.sub(r"<(style|script|pre).*?</\1>", " ", "\n".join(blocks), flags=re.S)  # code is not prose
    text = _TAG.sub(" ", _JINJA.sub(" ", text))
    return len(_WORD.findall(text))


def site_max(pages: int) -> int:
    return max(SITE_BASE, SITE_PER_PAGE * pages)


def audit() -> tuple[list[dict], list[str]]:
    rows, problems = [], []
    for rel in nav_pages():
        p = DOCS / rel
        md = p.read_text(encoding="utf-8") if p.exists() else ""
        words = count_words(md)
        t = re.search(r"^template:\s*(\S+)", md, re.M)
        if t:
            words += landing_words(t.group(1))  # template-rendered landing: its hero/prose counts like any page
        tldr = has_tldr(md)
        rows.append(dict(page=rel, words=words, tldr=tldr, read=reading_time(words)))
        if not p.exists():
            problems.append(f"{rel}: missing")
        if words > PAGE_MAX:
            problems.append(f"{rel}: {words} visible words > {PAGE_MAX} — collapse reference material into `??? note`")
        if not tldr and rel not in NO_TLDR_OK:
            problems.append(f"{rel}: no `!!! tldr` block after the H1")
    total = sum(r["words"] for r in rows)
    if total > site_max(len(rows)):
        SITE_MAX = site_max(len(rows))
        problems.append(f"site: {total} visible words > {SITE_MAX} — the site-wide guard; collapse or merge")
    return rows, problems


def main(argv: list[str]) -> int:
    rows, problems = audit()
    total = sum(r["words"] for r in rows)
    SITE_MAX = site_max(len(rows))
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
        print("PASS — every page scans in 3 minutes" if not problems else f"FAIL — {len(problems)} problem(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
