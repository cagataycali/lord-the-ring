"""mkdocs hook: reading-time badge under every H1, from the same word count as tools/docs_scan_budget.py.

Sets page.meta['word_count'] / page.meta['reading_time'] (main.html emits them as <meta> tags) and inserts
`<p class="rt-badge">· 2 min read · 431 words · for people holding the ring</p>` (audience from front-matter `for:`) right after the first H1 of the markdown, so the badge is
automatic and can never disagree with the CI budget.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from docs_scan_budget import count_words, reading_time  # noqa: E402

_H1 = re.compile(r"^# .+$", re.M)


def on_page_markdown(markdown: str, page, config, files):
    words = count_words(markdown)
    page.meta["word_count"] = words
    page.meta["reading_time"] = reading_time(words)
    if page.meta.get("template") or page.meta.get("hide_reading_time"):
        return markdown
    who = page.meta.get("for")
    who_html = f' · <span class="rt-for">for {who}</span>' if who else ""
    badge = f'<p class="rt-badge" aria-label="reading time and audience">· {reading_time(words)} · {words} words{who_html}</p>'
    m = _H1.search(markdown)
    if m:
        return markdown[: m.end()] + "\n\n" + badge + "\n" + markdown[m.end():]
    return badge + "\n\n" + markdown
