"""The prep studio (D-076, D-077): a student's own cases, rebuttals and speech drafts, and the scoring on them.

Two kinds of score are kept apart and labelled: the structure check (counted here: which parts have words in them,
nothing about quality) and rubric scores for quality, given by the student and by the teacher.
"""
from __future__ import annotations

import functools
import json
import pathlib
import random
import re

from app.db import Writer, one, rows
from app.errors import UserError
from app.util import now_iso
from app.web.auth import can_run_class

SIDES = {"aff": "Affirmative", "neg": "Negative"}
OTHER = {"aff": "neg", "neg": "aff"}
# (key, label, prompt, words needed for the structure check)
ARG_PARTS = [("claim", "Claim", "Your point in one sentence a listener could repeat.", 4),
             ("reason", "Reasoning", "Why it's true: the steps of logic, one after another.", 8),
             ("evidence", "Example or evidence", "A real example, case or comparison. Say where it comes from.", 6),
             ("impact", "Impact", "Why it matters, and how it proves the motion.", 6)]
REB_PARTS = [("they_say", "They say", "Their argument, summarised fairly, at its strongest.", 4),
             ("flaw", "But", "What's wrong with it: a flaw, a missing step or a false assumption.", 6),
             ("support", "Because", "Your reason or example.", 6),
             ("impact", "So", "Why winning this point matters for your side.", 5)]
PARTS = {"argument": ARG_PARTS, "rebuttal": REB_PARTS}
RUBRIC = {"argument": "argument_written", "rebuttal": "rebuttal_written"}
MAX_POINTS = {"argument": 6, "rebuttal": 20}
PART_MAX = 1200
WPM = 130          # speaking rate for the estimated time (stated on the page)


# A word has a letter or a digit in it, so the delivery marks (D-105: "/" for a pause, "*word*" for stress) and
# stray dashes are never counted. The same pattern is in speaking.js and coach.js.
WORD_RE = re.compile(r"\S*[A-Za-z0-9\u00C0-\u024F]\S*")


def words(text: str) -> int:
    return len(WORD_RE.findall(text or ""))


def structure(kind: str, parts: dict) -> dict:
    """The structure check: which parts have at least a few words. Says nothing about how good they are."""
    spec = PARTS[kind]
    done = [k for k, _, _, n in spec if words(parts.get(k, "")) >= n]
    return {"done": len(done), "total": len(spec), "complete": len(done) == len(spec),
            "missing": [label for k, label, _, _ in spec if k not in done]}


def rubric(conn, kind: str) -> dict | None:
    r = one(conn, "SELECT * FROM rubric WHERE code = ? AND deleted_at IS NULL", (RUBRIC[kind],))
    if not r:
        return None
    r["criteria"] = rows(conn, "SELECT * FROM rubric_criterion WHERE rubric_id = ? AND deleted_at IS NULL ORDER BY position", (r["id"],))
    for c in r["criteria"]:
        c["levels"] = rows(conn, "SELECT level, descriptor FROM rubric_descriptor WHERE criterion_id = ? AND deleted_at IS NULL "
                                 "ORDER BY level", (c["id"],))
    return r


def mean_score(scores: dict, rub: dict | None) -> float | None:
    """The mean of a point's rubric scores, as a fraction of each criterion's maximum (so 1.0 is full marks)."""
    if not rub:
        return None
    vals = []
    for c in rub["criteria"]:
        v = scores.get(c["code"])
        if v not in (None, ""):
            vals.append(float(v) / float(c["max_score"]))
    return sum(vals) / len(vals) if vals else None


# ---------- cases ----------

def can_see_student(conn, actor, student_id: int) -> bool:
    if actor is None:
        return False
    if actor.kind == "student":
        return actor.id == student_id
    st = one(conn, "SELECT class_id FROM student WHERE id = ?", (student_id,))
    return bool(st) and can_run_class(conn, actor, st["class_id"])


def get_case(conn, actor, case_id: int) -> dict:
    c = one(conn, "SELECT * FROM prep_case WHERE id = ? AND deleted_at IS NULL", (case_id,))
    if not c or not can_see_student(conn, actor, c["student_id"]):
        raise UserError("That case isn't yours to open.", 404 if not c else 403)
    return c


def create_case(w: Writer, student_id: int, motion_id: int | None, motion_text: str, side: str) -> int:
    if side not in SIDES:
        raise UserError("Choose a side: Affirmative or Negative.")
    if motion_id:
        m = one(w.conn, "SELECT * FROM motion_bank WHERE id = ? AND deleted_at IS NULL", (motion_id,))
        if not m:
            raise UserError("That motion isn't in the motion bank.")
        motion_text = m["motion"]
    motion_text = " ".join((motion_text or "").split())[:300]
    if len(motion_text) < 8:
        raise UserError("Choose a motion from the list, or type your own.")
    if not motion_id:
        m = one(w.conn, "SELECT id FROM motion_bank WHERE motion = ? AND deleted_at IS NULL", (motion_text,))
        motion_id = m["id"] if m else None
    t = now_iso()
    return w.insert("prep_case", {"student_id": student_id, "motion_id": motion_id, "motion": motion_text, "side": side,
                                  "created_at": t, "updated_at": t})


def _parts(form, kind: str) -> dict:
    out = {}
    for k, label, _, _ in PARTS[kind]:
        v = (form.get(f"part_{k}") or "").strip()
        if len(v) > PART_MAX:
            raise UserError(f"{label} is too long: keep it under {PART_MAX} characters. Speeches need short points.")
        out[k] = v
    return out


def _scores(form, rub: dict | None, prefix: str) -> dict:
    out = {}
    for c in (rub or {}).get("criteria", []):
        raw = form.get(f"{prefix}{c['code']}")
        if raw in (None, ""):
            continue
        try:
            v = float(raw)
        except ValueError:
            raise UserError(f"{c['name']}: choose a level.")
        if not c["min_score"] <= v <= c["max_score"]:
            raise UserError(f"{c['name']}: choose a level between {c['min_score']:g} and {c['max_score']:g}.")
        out[c["code"]] = v
    return out


SPEECH_MAX = 8000


def save_header(w: Writer, case: dict, form) -> None:
    """The team line and definition, or the written-out speech (D-087): each form sends only its own fields."""
    changes = {"updated_at": now_iso()}
    if "team_line" in form or "definition" in form:
        changes.update({"definition": (form.get("definition") or "").strip()[:PART_MAX], "team_line": (form.get("team_line") or "").strip()[:300]})
    if "speech_text" in form:
        text = (form.get("speech_text") or "").replace("\r\n", "\n").strip()
        if len(text) > SPEECH_MAX:
            raise UserError(f"Keep the speech under {SPEECH_MAX:,} characters.")
        changes["speech_text"] = text
    w.update("prep_case", case["id"], changes)


def save_point(w: Writer, case: dict, form) -> int:
    kind = form.get("kind")
    if kind not in PARTS:
        raise UserError("Unknown kind of point.")
    parts = _parts(form, kind)
    scores = _scores(form, rubric(w.conn, kind), "self_")
    speaker = form.get("speaker")
    speaker = int(speaker) if speaker in ("1", "2", "3", "4") else None
    pid = form.get("point_id")
    t = now_iso()
    if pid:
        p = one(w.conn, "SELECT * FROM prep_point WHERE id = ? AND case_id = ? AND deleted_at IS NULL", (int(pid), case["id"]))
        if not p:
            raise UserError("That point isn't in this case.", 404)
        w.update("prep_point", p["id"], {"parts": json.dumps(parts), "self_scores": json.dumps(scores), "speaker": speaker, "updated_at": t})
        out = p["id"]
    else:
        n = one(w.conn, "SELECT COUNT(*) AS n, COALESCE(MAX(position), 0) AS top FROM prep_point WHERE case_id = ? AND kind = ? "
                        "AND deleted_at IS NULL", (case["id"], kind))
        if n["n"] >= MAX_POINTS[kind]:
            raise UserError(f"A case holds up to {MAX_POINTS[kind]} {kind}s. Strengthen the ones you have, or remove one.")
        src = form.get("source_argument_id")
        src_id = None
        if src:
            a = one(w.conn, "SELECT * FROM motion_argument WHERE id = ? AND deleted_at IS NULL", (int(src),))
            if not a or a["motion_id"] != case["motion_id"] or a["side"] != OTHER[case["side"]]:
                raise UserError("That argument isn't one of the other side's for this motion.")
            if one(w.conn, "SELECT 1 FROM prep_point WHERE case_id = ? AND source_argument_id = ? AND deleted_at IS NULL", (case["id"], a["id"])):
                raise UserError("You've already written a rebuttal to that argument. Edit it instead.")
            src_id = a["id"]
        if not any(parts.values()):
            raise UserError("Write at least one part before saving.")
        out = w.insert("prep_point", {"case_id": case["id"], "kind": kind, "position": n["top"] + 1, "speaker": speaker,
                                      "source_argument_id": src_id, "parts": json.dumps(parts), "self_scores": json.dumps(scores),
                                      "updated_at": t})
    w.update("prep_case", case["id"], {"updated_at": t})
    return out


def delete_point(w: Writer, case: dict, point_id: int) -> None:
    p = one(w.conn, "SELECT id FROM prep_point WHERE id = ? AND case_id = ? AND deleted_at IS NULL", (point_id, case["id"]))
    if not p:
        raise UserError("That point isn't in this case.", 404)
    w.soft_delete("prep_point", p["id"])


def staff_score(w: Writer, case: dict, form) -> None:
    for p in rows(w.conn, "SELECT * FROM prep_point WHERE case_id = ? AND deleted_at IS NULL", (case["id"],)):
        scores = _scores(form, rubric(w.conn, p["kind"]), f"st_{p['id']}_")
        w.update("prep_point", p["id"], {"staff_scores": json.dumps(scores)})
    w.update("prep_case", case["id"], {"staff_comment": (form.get("staff_comment") or "").strip()[:2000]})


def case_view(conn, case: dict) -> dict:
    rubs = {k: rubric(conn, k) for k in PARTS}
    pts = rows(conn, "SELECT * FROM prep_point WHERE case_id = ? AND deleted_at IS NULL ORDER BY kind, position", (case["id"],))
    for p in pts:
        p["parts_d"] = json.loads(p["parts"] or "{}")
        p["self_d"] = json.loads(p["self_scores"] or "{}")
        p["staff_d"] = json.loads(p["staff_scores"] or "{}")
        p["check"] = structure(p["kind"], p["parts_d"])
        p["self_mean"] = mean_score(p["self_d"], rubs[p["kind"]])
        p["staff_mean"] = mean_score(p["staff_d"], rubs[p["kind"]])
    arguments = [p for p in pts if p["kind"] == "argument"]
    rebuttals = [p for p in pts if p["kind"] == "rebuttal"]
    by_source = {p["source_argument_id"]: p for p in rebuttals if p["source_argument_id"]}
    opposition = rows(conn, "SELECT * FROM motion_argument WHERE motion_id = ? AND side = ? AND deleted_at IS NULL ORDER BY position",
                      (case["motion_id"] or 0, OTHER[case["side"]]))
    for a in opposition:
        a["rebuttal"] = by_source.get(a["id"])
    custom = [p for p in rebuttals if not p["source_argument_id"]]
    summary = summarise(case, arguments, rebuttals, opposition)
    return {"case": case, "side_label": SIDES[case["side"]], "other_label": SIDES[OTHER[case["side"]]], "arguments": arguments,
            "opposition": opposition, "custom": custom, "rubrics": rubs, "arg_parts": ARG_PARTS, "reb_parts": REB_PARTS,
            "summary": summary, "max_points": MAX_POINTS}


def summarise(case: dict, arguments: list, rebuttals: list, opposition: list) -> dict:
    to_rebut = len(opposition) + sum(1 for p in rebuttals if not p["source_argument_id"])
    means = lambda key: [p[key] for p in arguments + rebuttals if p[key] is not None]
    sm, tm = means("self_mean"), means("staff_mean")
    return {"arguments_done": sum(1 for p in arguments if p["check"]["complete"]), "arguments": len(arguments),
            "rebuttals_done": sum(1 for p in rebuttals if p["check"]["complete"]), "to_rebut": to_rebut,
            "team_line": words(case["team_line"]) >= 5, "definition": words(case["definition"]) >= 8,
            "self": sum(sm) / len(sm) if sm else None, "staff": sum(tm) / len(tm) if tm else None}


def cases_for(conn, student_id: int) -> list[dict]:
    out = rows(conn, "SELECT * FROM prep_case WHERE student_id = ? AND deleted_at IS NULL ORDER BY updated_at DESC", (student_id,))
    for c in out:
        v = case_view(conn, c)
        c["summary"] = v["summary"]
        c["side_label"] = SIDES[c["side"]]
    return out


# ---------- speech drafts ----------

# Template groups (D-105). The group also picks the speech coach's kind, so a debate speech gets the debate
# techniques (rebuttal, team line) and a Model UN speech the committee ones.
GROUPS = [("speech", "Speeches"), ("debate", "Debating"), ("mun", "Model UN")]
SEED_TEMPLATES = pathlib.Path(__file__).resolve().parents[2] / "db" / "seed" / "speech_templates.json"


@functools.lru_cache(maxsize=1)
def template_meta() -> dict:
    """What the seed file says beyond the speech_template table: each template's group and, per section, the
    techniques the structure check looks for ("expect": any one of them will do). Read from the file so the
    templates already in a database get them without a migration. A template a teacher adds is a plain speech."""
    try:
        data = json.loads(SEED_TEMPLATES.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return {t["code"]: {"group": t.get("group", "speech"),
                        "expect": {s["key"]: list(s.get("expect", [])) for s in t.get("sections", [])}} for t in data}


def templates(conn, kind: str | None = None) -> list[dict]:
    ts = rows(conn, "SELECT * FROM speech_template WHERE deleted_at IS NULL" + (" AND kind = ?" if kind else "") + " ORDER BY position, id",
              (kind,) if kind else ())
    meta = template_meta()
    for t in ts:
        try:
            t["sections_l"] = json.loads(t["sections"] or "[]")
        except ValueError:
            t["sections_l"] = []
        t["group"] = meta.get(t["code"], {}).get("group", "speech")
    return ts


def grouped_templates(conn) -> list[tuple[str, str, list[dict]]]:
    """The prepared templates in their groups, for the "Write a speech" form: [(group, name, templates)]."""
    ts = templates(conn, "prepared")
    return [(g, name, [t for t in ts if t["group"] == g]) for g, name in GROUPS if any(t["group"] == g for t in ts)]


def get_speech(conn, actor, speech_id: int) -> dict:
    s = one(conn, "SELECT * FROM prep_speech WHERE id = ? AND deleted_at IS NULL", (speech_id,))
    if not s or not can_see_student(conn, actor, s["student_id"]):
        raise UserError("That speech isn't yours to open.", 404 if not s else 403)
    return s


def create_speech(w: Writer, student_id: int, template_code: str, title: str) -> int:
    t = one(w.conn, "SELECT * FROM speech_template WHERE code = ? AND kind = 'prepared' AND deleted_at IS NULL", (template_code,))
    if not t:
        raise UserError("Choose a speech template.")
    title = " ".join((title or "").split())[:120] or t["name"]
    n = now_iso()
    return w.insert("prep_speech", {"student_id": student_id, "template_code": t["code"], "title": title, "sections": "{}",
                                    "target_seconds": 180, "created_at": n, "updated_at": n})


def save_speech(w: Writer, sp: dict, form) -> None:
    view = speech_view(w.conn, sp)
    sections = {}
    for sec in view["sections"]:
        v = (form.get(f"sec_{sec['key']}") or "").strip()
        limit = SPEECH_MAX if len(view["sections"]) == 1 else 4000       # "Write it your way" is one box for the whole speech
        if len(v) > limit:
            raise UserError(f"{sec['label']} is too long (over {limit:,} characters).")
        sections[sec["key"]] = v
    try:
        target = max(30, min(int(form.get("target_seconds") or sp["target_seconds"]), 900))
    except ValueError:
        target = sp["target_seconds"]
    w.update("prep_speech", sp["id"], {"sections": json.dumps(sections), "target_seconds": target,
                                       "title": " ".join((form.get("title") or sp["title"]).split())[:120] or sp["title"],
                                       "updated_at": now_iso()})


def speech_view(conn, sp: dict) -> dict:
    t = one(conn, "SELECT * FROM speech_template WHERE code = ?", (sp["template_code"],))
    secs = json.loads(t["sections"] or "[]") if t else []
    text = json.loads(sp["sections"] or "{}")
    # Sections a template no longer has stay visible, so nothing a student wrote is hidden by a template edit.
    keys = {s["key"] for s in secs}
    secs = secs + [{"key": k, "label": k.replace("_", " ").capitalize(), "prompt": ""} for k in text if k not in keys]
    meta = template_meta().get(sp["template_code"], {})
    expect = meta.get("expect", {})
    for s in secs:
        s["text"] = text.get(s["key"], "")
        s["words"] = words(s["text"])
        s["expect"] = expect.get(s["key"], [])
    total = sum(s["words"] for s in secs)
    return {"speech": sp, "template": t, "sections": secs, "words": total, "seconds": round(total / WPM * 60), "wpm": WPM,
            "coach_kind": meta.get("group", "speech")}


def speeches_for(conn, student_id: int) -> list[dict]:
    out = rows(conn, "SELECT * FROM prep_speech WHERE student_id = ? AND deleted_at IS NULL ORDER BY updated_at DESC", (student_id,))
    for s in out:
        v = speech_view(conn, s)
        s["words"], s["seconds"] = v["words"], v["seconds"]
        # Any feedback from a teacher (D-106): an overall comment, a comment on a part, or rubric scores.
        s["feedback"] = bool(s["staff_comment"] or json.loads(s.get("staff_scores") or "{}") or
                             one(conn, "SELECT 1 AS x FROM speech_comment WHERE speech_id = ? AND deleted_at IS NULL LIMIT 1", (s["id"],)))
    return out


# ---------- practice material ----------

def practice_material(conn, student_id: int, level: str | None = None) -> dict:
    """Topics for the practice page: impromptu topics, the student's own speech drafts, and a sample of the
    other side's likely arguments for rebuttal drills."""
    imp = [{"text": t["topic"], "level": t["level"]} for t in rows(conn, "SELECT topic, level FROM impromptu_topic WHERE deleted_at IS NULL")]
    own = [{"text": s["title"], "seconds": s["target_seconds"], "id": s["id"]} for s in speeches_for(conn, student_id)]
    args = rows(conn, "SELECT a.argument, a.side, m.motion, m.level FROM motion_argument a JOIN motion_bank m ON m.id = a.motion_id "
                      "WHERE a.deleted_at IS NULL AND m.deleted_at IS NULL")
    random.shuffle(args)
    drill = [{"text": a["argument"], "level": a["level"],
              "context": f"Motion: {a['motion']}. The {SIDES[a['side']]} might argue this; you rebut it."} for a in args[:60]]
    return {"impromptu": imp, "prepared": own, "rebuttal": drill}


def class_overview(conn, class_id: int) -> list[dict]:
    students = rows(conn, "SELECT id, first_name, last_initial FROM student WHERE class_id = ? AND deleted_at IS NULL AND active = 1 "
                          "ORDER BY first_name, last_initial", (class_id,))
    return overview(conn, students)


def overview(conn, students: list[dict]) -> list[dict]:
    """Each student's cases (with how much of the speech is written), speeches, practice and when they last saved."""
    for s in students:
        s["cases"] = cases_for(conn, s["id"])
        s["speeches"] = speeches_for(conn, s["id"])
        s["practice"] = one(conn, "SELECT COUNT(*) AS n FROM practice_speech WHERE student_id = ? AND deleted_at IS NULL", (s["id"],))["n"]
        for c in s["cases"]:
            c["speech_words"] = words(c["speech_text"])
        s["last_saved"] = max([x["updated_at"] for x in s["cases"] + s["speeches"]], default=None)
    return students


# ---------- goals after a rehearsal (D-105) ----------

GOAL_MAX = 200
# Quick picks for the goal box: things a speaker can try next time. The student can type their own instead.
GOAL_PICKS = ["Slow down", "Pause after each main point", "Look up from my cards more", "Speak louder",
              "Cut it to the time", "A stronger ending", "Fewer fillers (um, like)", "Stress the key words"]


def goals(conn, speech_id: int) -> list[dict]:
    return rows(conn, "SELECT * FROM speech_goal WHERE speech_id = ? AND deleted_at IS NULL ORDER BY id DESC", (speech_id,))


def current_goal(conn, speech_id: int) -> dict | None:
    return one(conn, "SELECT * FROM speech_goal WHERE speech_id = ? AND done_at IS NULL AND deleted_at IS NULL "
                     "ORDER BY id DESC LIMIT 1", (speech_id,))


def set_goal(w: Writer, sp: dict, text: str) -> int:
    """A new goal for next time. Any goal still open on this speech is ticked off: one goal at a time."""
    text = " ".join((text or "").split())[:GOAL_MAX]
    if not text:
        raise UserError("Write one thing to work on next time, or pick one.")
    n = now_iso()
    old = current_goal(w.conn, sp["id"])
    if old:
        w.update("speech_goal", old["id"], {"done_at": n})
    return w.insert("speech_goal", {"speech_id": sp["id"], "student_id": sp["student_id"], "goal": text, "created_at": n})


def finish_goal(w: Writer, sp: dict, goal_id: int) -> None:
    g = one(w.conn, "SELECT * FROM speech_goal WHERE id = ? AND speech_id = ? AND deleted_at IS NULL", (goal_id, sp["id"]))
    if not g:
        raise UserError("That goal isn't on this speech.", 404)
    if not g["done_at"]:
        w.update("speech_goal", g["id"], {"done_at": now_iso()})


# ---------- drafts: saved copies to compare and go back to (D-106) ----------

MAX_VERSIONS = 30
LABEL_MAX = 60


def versions(conn, speech_id: int) -> list[dict]:
    out = rows(conn, "SELECT * FROM speech_version WHERE speech_id = ? AND deleted_at IS NULL ORDER BY id DESC", (speech_id,))
    for v in out:
        v["words"] = sum(words(t) for t in json.loads(v["sections"] or "{}").values())
    return out


def save_version(w: Writer, sp: dict, label: str = "") -> int:
    n = len(versions(w.conn, sp["id"]))
    if n >= MAX_VERSIONS:
        raise UserError(f"This speech has {MAX_VERSIONS} saved drafts. Delete an old one to save another.")
    label = " ".join((label or "").split())[:LABEL_MAX] or f"Draft {n + 1}"
    return w.insert("speech_version", {"speech_id": sp["id"], "student_id": sp["student_id"], "label": label,
                                       "title": sp["title"], "sections": sp["sections"] or "{}", "created_at": now_iso()})


def get_version(conn, sp: dict, version_id: int) -> dict:
    v = one(conn, "SELECT * FROM speech_version WHERE id = ? AND speech_id = ? AND deleted_at IS NULL", (version_id, sp["id"]))
    if not v:
        raise UserError("That draft isn't on this speech.", 404)
    return v


def restore_version(w: Writer, sp: dict, version_id: int) -> None:
    """Go back to a draft. What's there now is saved as a draft first, so nothing is lost."""
    v = get_version(w.conn, sp, version_id)
    if (sp["sections"] or "{}") != v["sections"]:
        if len(versions(w.conn, sp["id"])) >= MAX_VERSIONS:
            raise UserError(f"Delete an old draft first: the speech as it is now is saved as a draft before going back.")
        save_version(w, sp, f"Before going back to {v['label']}"[:LABEL_MAX])
    w.update("prep_speech", sp["id"], {"sections": v["sections"], "updated_at": now_iso()})


_PIECE = re.compile(r"\s+|[^\s]+")


def diff_words(old: str, new: str) -> list[tuple[str, str]]:
    """The change from old to new, word by word: [(op, text)] with op "same", "add" or "cut"."""
    import difflib
    a, b = _PIECE.findall(old or ""), _PIECE.findall(new or "")
    out: list[tuple[str, str]] = []
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if op == "equal":
            out.append(("same", "".join(a[i1:i2])))
            continue
        if i2 > i1:
            out.append(("cut", "".join(a[i1:i2])))
        if j2 > j1:
            out.append(("add", "".join(b[j1:j2])))
    return out


def compare(conn, sp: dict, a: str, b: str) -> dict:
    """Two versions of a speech side by side ("now" or a draft's id), part by part."""
    def load(which: str) -> tuple[str, dict]:
        if which == "now":
            return "Now", json.loads(sp["sections"] or "{}")
        v = get_version(conn, sp, int(which))
        return v["label"], json.loads(v["sections"] or "{}")
    (la, ta), (lb, tb) = load(a), load(b)
    view = speech_view(conn, sp)
    keys = [s["key"] for s in view["sections"]] + [k for k in {**ta, **tb} if k not in {s["key"] for s in view["sections"]}]
    labels = {s["key"]: s["label"] for s in view["sections"]}
    parts = []
    for k in keys:
        old, new = ta.get(k, ""), tb.get(k, "")
        if not old and not new:
            continue
        d = diff_words(old, new)
        parts.append({"key": k, "label": labels.get(k, k.replace("_", " ").capitalize()), "diff": d, "same": old == new,
                      "added": sum(words(t) for op, t in d if op == "add"), "cut": sum(words(t) for op, t in d if op == "cut")})
    return {"a": a, "b": b, "a_label": la, "b_label": lb, "parts": parts,
            "a_words": sum(words(t) for t in ta.values()), "b_words": sum(words(t) for t in tb.values())}


# ---------- a teacher's comments on each part or paragraph, and a rubric (D-106) ----------

SPEECH_RUBRIC = "speech_written"
COMMENT_MAX = 1000


def speech_rubric(conn) -> dict | None:
    r = one(conn, "SELECT * FROM rubric WHERE code = ? AND deleted_at IS NULL", (SPEECH_RUBRIC,))
    if not r:
        return None
    r["criteria"] = rows(conn, "SELECT * FROM rubric_criterion WHERE rubric_id = ? AND deleted_at IS NULL ORDER BY position", (r["id"],))
    for c in r["criteria"]:
        c["levels"] = rows(conn, "SELECT level, descriptor FROM rubric_descriptor WHERE criterion_id = ? AND deleted_at IS NULL "
                                 "ORDER BY level", (c["id"],))
    return r


def paras(text: str) -> list[str]:
    return [p.strip() for p in re.split(r"\n\s*\n", (text or "").replace("\r\n", "\n")) if p.strip()]


def comments(conn, speech_id: int) -> dict:
    """{section key: [comment]}, oldest first, each with the teacher's name."""
    out: dict = {}
    for c in rows(conn, "SELECT sc.*, st.name AS staff_name FROM speech_comment sc LEFT JOIN staff st ON st.id = sc.staff_id "
                        "WHERE sc.speech_id = ? AND sc.deleted_at IS NULL ORDER BY sc.id", (speech_id,)):
        out.setdefault(c["section_key"], []).append(c)
    return out


def add_comment(w: Writer, sp: dict, staff_id: int | None, form) -> int:
    view = speech_view(w.conn, sp)
    sec = next((s for s in view["sections"] if s["key"] == (form.get("section_key") or "")), None)
    if not sec:
        raise UserError("Choose a part of the speech to comment on.")
    body = (form.get("body") or "").strip()[:COMMENT_MAX]
    if not body:
        raise UserError("Write a comment first.")
    para, quote = None, ""
    if (form.get("para") or "").strip():
        try:
            para = int(form.get("para"))
        except ValueError:
            raise UserError("That paragraph isn't in the speech.")
        ps = paras(sec["text"])
        if not 0 <= para < len(ps):
            raise UserError("That paragraph isn't in the speech any more. Reload the page.")
        q = " ".join(ps[para].split())
        quote = q if len(q) <= 80 else q[:77].rsplit(" ", 1)[0] + " …"
    return w.insert("speech_comment", {"speech_id": sp["id"], "staff_id": staff_id, "section_key": sec["key"], "para": para,
                                       "quote": quote, "body": body, "created_at": now_iso()})


def delete_comment(w: Writer, sp: dict, comment_id: int) -> None:
    c = one(w.conn, "SELECT id FROM speech_comment WHERE id = ? AND speech_id = ? AND deleted_at IS NULL", (comment_id, sp["id"]))
    if not c:
        raise UserError("That comment isn't on this speech.", 404)
    w.soft_delete("speech_comment", c["id"])


def staff_speech_scores(w: Writer, sp: dict, form) -> None:
    scores = _scores(form, speech_rubric(w.conn), "rb_")
    w.update("prep_speech", sp["id"], {"staff_scores": json.dumps(scores), "staff_comment": (form.get("staff_comment") or "").strip()[:2000]})


def score_rows(conn, sp: dict) -> list[dict]:
    """The rubric as the student sees it: each criterion with the teacher's level and what it means."""
    rub = speech_rubric(conn)
    scores = json.loads(sp.get("staff_scores") or "{}")
    out = []
    for c in (rub or {}).get("criteria", []):
        v = scores.get(c["code"])
        if v in (None, ""):
            continue
        lv = next((l["descriptor"] for l in c["levels"] if l["level"] == int(float(v))), "")
        out.append({"name": c["name"], "level": int(float(v)), "max": int(c["max_score"]), "descriptor": lv})
    return out


# ---------- self-review after a recorded rehearsal (D-106) ----------

# What a speaker can tick about their own rehearsal. Codes are stored; the wording can change.
REVIEW_TICKS = [
    ("pace", "I spoke at a steady pace, not rushed"),
    ("pauses", "I paused after my main points"),
    ("fillers", "I hardly said um, ah or like"),
    ("eyes", "I looked up from my notes"),
    ("voice", "My voice was loud and clear enough"),
    ("ending", "My ending was strong"),
    ("time", "I finished within my time"),
]


def save_review(w: Writer, sp: dict, form) -> int:
    codes = {c for c, _ in REVIEW_TICKS}
    ticks = [t for t in form.getlist("tick") if t in codes] if hasattr(form, "getlist") else []
    rid = w.insert("speech_review", {"speech_id": sp["id"], "student_id": sp["student_id"], "ticks": json.dumps(sorted(set(ticks))),
                                     "recorded": 1 if form.get("recorded") == "1" else 0, "created_at": now_iso()})
    if (form.get("goal") or form.get("pick") or "").strip():
        set_goal(w, sp, form.get("goal") or form.get("pick"))
    return rid


def reviews(conn, speech_id: int, limit: int = 5) -> list[dict]:
    labels = dict(REVIEW_TICKS)
    out = rows(conn, "SELECT * FROM speech_review WHERE speech_id = ? AND deleted_at IS NULL ORDER BY id DESC LIMIT ?", (speech_id, limit))
    for r in out:
        t = json.loads(r["ticks"] or "[]")
        r["ticked"] = [labels[c] for c, _ in REVIEW_TICKS if c in t]
        r["missed"] = [labels[c] for c, _ in REVIEW_TICKS if c not in t]
        r["n"], r["of"] = len(r["ticked"]), len(REVIEW_TICKS)
    return out
