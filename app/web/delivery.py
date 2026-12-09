"""Delivery marks (D-105): a student types "/" where they'll pause ("//" for a long pause) and "*word*" for a word
or a few words to stress. The text is stored exactly as typed; these functions only change how it is shown.

- `marked(text)` is the Jinja filter `delivery`: the text escaped first, then only two kinds of markup added
  (a stress <strong> and a pause <span>), so no stored markup ever reaches the page (D-083).
- `plain(text)` drops the marks, for dot points and anywhere the marks would be noise.
- `runs(text)` splits the text into (piece, kind) for the Word export.
"""
from __future__ import annotations

import re

from markupsafe import Markup, escape

# A pause is a slash standing on its own: "and / then", not "and/or" or a date.
PAUSE_RE = re.compile(r"(?:(?<=\s)|^)(//?)(?=\s|$)", re.M)
# Stress is *one to a few words* on one line, with no space just inside the stars, so "5 * 3" is left alone.
STRESS_RE = re.compile(r"\*(?=[^\s*])([^*\n]{1,80}?)(?<=[^\s*])\*")


def plain(text: str) -> str:
    t = STRESS_RE.sub(r"\1", text or "")
    t = PAUSE_RE.sub("", t)
    return re.sub(r"[ \t]{2,}", " ", t).replace(" \n", "\n").strip()


def runs(text: str) -> list[tuple[str, str]]:
    """[(piece, "text" | "stress" | "pause" | "long")], in order, covering the whole text."""
    out: list[tuple[str, str]] = []
    pos = 0
    marks = sorted([(m.start(), m.end(), "stress", m.group(1)) for m in STRESS_RE.finditer(text or "")] +
                   [(m.start(), m.end(), "long" if m.group(1) == "//" else "pause", m.group(1)) for m in PAUSE_RE.finditer(text or "")])
    for s, e, kind, piece in marks:
        if s < pos:                     # a slash inside a stressed phrase stays part of it
            continue
        if s > pos:
            out.append((text[pos:s], "text"))
        out.append((piece, kind))
        pos = e
    if pos < len(text or ""):
        out.append((text[pos:], "text"))
    return out


def marked(text) -> Markup:
    html = []
    for piece, kind in runs(str(text or "")):
        if kind == "stress":
            html.append(f'<strong class="dm-stress">{escape(piece)}</strong>')
        elif kind == "pause":
            html.append('<span class="dm-pause" role="img" aria-label="pause">/</span>')
        elif kind == "long":
            html.append('<span class="dm-pause dm-long" role="img" aria-label="long pause">//</span>')
        else:
            html.append(str(escape(piece)))
    return Markup("".join(html))


def counts(text: str) -> dict:
    t = text or ""
    return {"stress": len(STRESS_RE.findall(t)), "pause": len(PAUSE_RE.findall(t))}
