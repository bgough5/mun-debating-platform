"""Exports: CSV (standard library), Word (python-docx). PDF is the browser's
print-to-PDF from print stylesheets (D-016), so there is no PDF code here.
"""
from __future__ import annotations

import csv
import io

from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Pt, RGBColor

from app.web.design import TOKENS
from app.web.safety import csv_safe, csv_unguard

from app.modules.admin.tables import SECRET_COLUMNS


def csv_bytes(rows: list[dict], columns: list[str] | None = None) -> bytes:
    """UTF-8 with a byte-order mark so Excel opens accents (Türkiye, Côte d'Ivoire) correctly."""
    if columns is None:
        columns = list(rows[0].keys()) if rows else []
    columns = [c for c in columns if c not in SECRET_COLUMNS]
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\r\n")
    w.writerow(columns)
    for r in rows:
        # csv_safe: student-typed text must not open in Excel as a formula (S-1, D-083).
        w.writerow(["" if r.get(c) is None else csv_safe(r.get(c)) for c in columns])
    return ("﻿" + buf.getvalue()).encode("utf-8")


def read_csv(data: bytes) -> list[dict]:
    text = data.decode("utf-8-sig")
    return [{k: csv_unguard(v) for k, v in row.items()} for row in csv.DictReader(io.StringIO(text))]


LOGO = Path(__file__).resolve().parent / "static" / "soc_logo.png"


def _rgb(token: str) -> RGBColor:
    return RGBColor.from_string(TOKENS[token].lstrip("#"))


def _letterhead(doc: Document) -> None:
    """South Oakleigh letterhead in the page header of every exported document (D-058)."""
    header = doc.sections[0].header
    p = header.paragraphs[0]
    if LOGO.exists():
        p.add_run().add_picture(str(LOGO), width=Pt(34))
    run = p.add_run("  South Oakleigh College")
    run.bold = True
    run.font.name = "Cambria"
    run.font.size = Pt(13)
    run.font.color.rgb = _rgb("maroon-dk")
    sub = header.add_paragraph("Public Speaking, Debating & Model United Nations")
    sub.runs[0].font.size = Pt(9)
    sub.runs[0].font.color.rgb = _rgb("muted")
    sub.alignment = WD_ALIGN_PARAGRAPH.LEFT


def _doc(title: str, subtitle: str = "") -> Document:
    doc = Document()
    style = doc.styles["Normal"]
    style.font.name = "Calibri"
    style.font.size = Pt(11)
    for name in ("Title", "Heading 1", "Heading 2", "Heading 3"):
        h = doc.styles[name]
        h.font.name = "Cambria"
        h.font.color.rgb = _rgb("maroon-dk")
    doc.core_properties.title = title
    doc.core_properties.author = "South Oakleigh College"
    _letterhead(doc)
    doc.add_heading(title, level=0)
    if subtitle:
        doc.add_paragraph(subtitle)
    return doc


def docx_bytes(doc: Document) -> bytes:
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def resolution_docx(resolution: dict, committee: dict, preambular: list[dict], operative: list[dict],
                    sponsors: list[str]) -> bytes:
    doc = _doc(resolution["title"], committee["name"])
    if sponsors:
        doc.add_paragraph("Sponsors: " + ", ".join(sponsors))
    for p in preambular:
        para = doc.add_paragraph(p["text"])
        para.paragraph_format.left_indent = Pt(18)
    for p in operative:
        para = doc.add_paragraph()
        para.add_run(f"{p['position']}. ").bold = True
        para.add_run(p["text"])
    return docx_bytes(doc)


def text_docx(title: str, body: str, subtitle: str = "") -> bytes:
    """A plain document from text (minutes, run sheets, MC scripts). Lines in CAPITALS become headings."""
    doc = _doc(title, subtitle)
    for line in body.splitlines():
        s = line.rstrip()
        if not s:
            continue
        if s.isupper() and len(s) < 80:
            doc.add_heading(s.title(), level=2)
        elif s.startswith("- "):
            doc.add_paragraph(s[2:], style="List Bullet")
        else:
            doc.add_paragraph(s)
    return docx_bytes(doc)


def table_docx(title: str, headers: list[str], rows: list[list], subtitle: str = "") -> bytes:
    doc = _doc(title, subtitle)
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = "Table Grid"
    for i, h in enumerate(headers):
        t.rows[0].cells[i].text = str(h)
    for r in rows:
        cells = t.add_row().cells
        for i, v in enumerate(r):
            cells[i].text = "" if v is None else str(v)
    return docx_bytes(doc)


def speech_docx(view: dict, goal: str = "") -> bytes:
    """A student's prepared speech as a Word document (D-105): their own words, part by part, with the delivery
    marks kept (stress in bold, pauses as a gold slash) so it prints the way they rehearse it."""
    from app.web.delivery import counts, runs
    sp, t = view["speech"], view["template"]
    m, s = divmod(int(view["seconds"]), 60)
    tm, ts = divmod(int(sp["target_seconds"]), 60)
    doc = _doc(sp["title"], f"{t['name'] if t else 'Speech'} · {view['words']} words, about {m}:{s:02d} at "
                            f"{view['wpm']} words a minute · target {tm}:{ts:02d}")
    many = len(view["sections"]) > 1
    marks = {"stress": 0, "pause": 0}
    for sec in view["sections"]:
        text = (sec["text"] or "").replace("\r\n", "\n")
        if not text.strip():
            continue
        if many:
            doc.add_heading(sec["label"], level=2)
        for k, v in counts(text).items():
            marks[k] += v
        for para in [p.strip() for p in text.split("\n\n") if p.strip()]:
            out = doc.add_paragraph()
            for piece, kind in runs(" ".join(para.split())):
                r = out.add_run(piece)
                if kind == "stress":
                    r.bold = True
                elif kind in ("pause", "long"):
                    r.bold = True
                    r.font.color.rgb = _rgb("gold-text")
    if goal:
        doc.add_heading("Working on", level=2)
        doc.add_paragraph(goal)
    if marks["stress"] or marks["pause"]:
        note = doc.add_paragraph("Delivery marks: / pause, // long pause, bold words to stress.")
        note.runs[0].italic = True
    return docx_bytes(doc)

