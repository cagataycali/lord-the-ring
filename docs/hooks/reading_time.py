"""mkdocs hook: the page hero — eyebrow · H1 · dek · chip row — generated from front-matter + nav, never typed by hand.

Sets page.meta['word_count'] / page.meta['reading_time'] (main.html emits them as <meta> tags) from the same word count
as tools/docs_scan_budget.py, so the badge can never disagree with the CI budget. Then wraps the first H1:

    <p class="eyebrow">Protocol</p>                       ← nav section the page lives in
    # Framing                                             ← the page's own H1, untouched
    <p class="dek">The 10-byte JY frame header …</p>      ← front-matter `description:` (also the og:description)
    <ul class="page-meta"> for hackers · 1 min · 240 words · proven live </ul>
                                                          ← `for:` audience, reading time, `status:` proven|apk|mixed|dead

Opt out per page with `hide_reading_time: true` (pages with `template:` are skipped — the landing owns its own hero).
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from docs_scan_budget import count_words, reading_time  # noqa: E402

_H1 = re.compile(r"^# .+$", re.M)


_STATUS = {"proven": "proven live", "live": "proven live", "apk": "APK-only", "mixed": "live + APK", "dead": "never sent"}


def _section(page) -> str:
    """Title of the nav section the page sits in ('Protocol'), or '' at the top level / for section indexes."""
    parent = getattr(page, "parent", None)
    if parent is None or not getattr(parent, "title", None):
        return ""
    if getattr(page, "is_index", False) and parent.title.lower() == page.title.lower():
        return ""
    return parent.title


def _hero(page, words: int) -> tuple[str, str]:
    """(html before the H1, html after the H1)."""
    section = _section(page)
    before = f'<p class="eyebrow">{section}</p>\n\n' if section else ""
    chips = []
    who = page.meta.get("for")
    if who:
        chips.append(f'<li class="chip chip--for">{who}</li>')
    chips.append(f'<li class="chip">{reading_time(words)}</li>')
    chips.append(f'<li class="chip">{words} words</li>')
    status = str(page.meta.get("status", "")).lower()
    if status in _STATUS:
        chips.append(f'<li class="chip chip--status chip--{status}">{_STATUS[status]}</li>')
    desc = page.meta.get("description")
    dek = f'<p class="dek">{desc}</p>\n' if desc else ""
    meta = '<ul class="page-meta" aria-label="audience, reading time and status">' + "".join(chips) + "</ul>"
    return before, dek + meta


def on_page_markdown(markdown: str, page, config, files):
    words = count_words(markdown)
    page.meta["word_count"] = words
    page.meta["reading_time"] = reading_time(words)
    if page.meta.get("template") or page.meta.get("hide_reading_time"):
        return markdown
    before, after = _hero(page, words)
    m = _H1.search(markdown)
    if m:
        return markdown[: m.start()] + before + markdown[m.start() : m.end()] + "\n\n" + after + "\n" + markdown[m.end() :]
    return before + after + "\n\n" + markdown
