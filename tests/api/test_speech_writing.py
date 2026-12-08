"""D-105: speech writing. More templates in groups, a structure check for each part, delivery marks ("/" a pause,
*word* stress), the teleprompter, a goal after each rehearsal, and the speech as a Word document."""
import io
import json
import re
from pathlib import Path

from docx import Document

from app.db import SYSTEM
from app.modules.debating import cuecards as K
from app.modules.debating import prep as P
from app.web import coach as C
from app.web.delivery import marked, plain, runs
from tests.api.helpers import join_as
from tests.conftest import db_one, db_rows

ROOT = Path(__file__).resolve().parents[2]


def students(app, n):
    return [r["id"] for r in db_rows(app, "SELECT id FROM student WHERE active = 1 ORDER BY id LIMIT ?", (n,))]


def new_speech(c, code="persuasive", title="Uniforms", **sections):
    r = c.post("/me/prep/speeches", {"template_code": code, "title": title}, follow_redirects=False)
    sid = int(re.search(r"/me/prep/speeches/(\d+)", r.headers["location"]).group(1))
    if sections:
        c.post(f"/me/prep/speeches/{sid}", {"title": title, "target_seconds": "120", **{f"sec_{k}": v for k, v in sections.items()}})
    return sid


# ---------- templates ----------

def test_every_template_is_seeded_in_a_group_and_expects_only_what_its_coach_can_spot(app):
    seed = json.loads((ROOT / "app/db/seed/speech_templates.json").read_text(encoding="utf-8"))
    codes = {r["code"] for r in db_rows(app, "SELECT code FROM speech_template WHERE deleted_at IS NULL")}
    assert {t["code"] for t in seed} <= codes
    groups = dict(P.GROUPS)
    for t in seed:
        assert t.get("group", "speech") in groups, t["code"]
        if t["kind"] != "prepared":
            continue
        spot = {x["code"] for x in C.techniques(t["group"]) if x["pattern"] or x["code"] == "anaphora"}
        keys = [s["key"] for s in t["sections"]]
        assert len(keys) == len(set(keys)), t["code"]
        for s in t["sections"]:
            assert set(s.get("expect", [])) <= spot | {"teamline"}, (t["code"], s["key"])
    with app.state.db.read() as conn:
        grouped = P.grouped_templates(conn)
    assert [g for g, _, _ in grouped] == ["speech", "debate", "mun"]
    names = {g: [t["code"] for t in ts] for g, _, ts in grouped}
    assert {"deb_first_aff", "deb_first_neg", "deb_second", "deb_third", "deb_reply"} <= set(names["debate"])
    assert {"mun_opening", "mun_reply", "mun_amend"} <= set(names["mun"])
    assert {"persuasive", "monroe", "problem", "free"} <= set(names["speech"])


def test_the_home_page_offers_the_templates_in_groups(app):
    c = join_as(app, students(app, 1)[0])
    page = c.get("/me/prep").text
    assert "<legend>Speeches</legend>" in page and "<legend>Debating</legend>" in page and "<legend>Model UN</legend>" in page
    assert page.count('name="template_code"') >= 19 - 4            # the four impromptu structures are for practice, not here
    assert len(re.findall(r'name="template_code" value="\w+" checked', page)) == 1


def test_a_debate_template_gets_the_debate_coach_and_each_part_says_what_it_needs(app):
    c = join_as(app, students(app, 1)[0])
    sid = new_speech(c, "deb_second", "Second speaker")
    page = c.get(f"/me/prep/speeches/{sid}").text
    cfg = json.loads(re.search(r'<script type="application/json" data-coach-config>(.*?)</script>', page, re.S).group(1))
    assert cfg["kind"] == "debate" and "rebuttal" in {t["code"] for t in cfg["techniques"]}
    assert 'id="sec-rebuttal"' in page and 'data-coach-expect="rebuttal contrast"' in page
    mun = new_speech(c, "mun_opening", "Opening")
    assert '"kind": "mun"' in c.get(f"/me/prep/speeches/{mun}").text
    plain_speech = new_speech(c, "free", "Free")
    assert "data-coach-expect" not in c.get(f"/me/prep/speeches/{plain_speech}").text


# ---------- delivery marks ----------

def test_delivery_marks_are_shown_escaped_and_never_counted_as_words():
    t = "We must act / now. *Not tomorrow.* And/or 5 * 3 // <b>bold</b>"
    html = str(marked(t))
    assert '<strong class="dm-stress">Not tomorrow.</strong>' in html
    assert html.count('class="dm-pause"') == 1 and 'class="dm-pause dm-long"' in html
    assert "And/or 5 * 3" in html and "&lt;b&gt;bold&lt;/b&gt;" in html and "<b>" not in html
    assert plain(t) == "We must act now. Not tomorrow. And/or 5 * 3 <b>bold</b>"
    assert "".join(f"*{p}*" if k == "stress" else p for p, k in runs(t)) == t     # the pieces cover the text exactly
    assert P.words("We must / act *now*") == 4 and P.words("— / //") == 0
    # The browser counts words the same way (speaking.js, coach.js).
    for js in ("speaking.js", "coach.js"):
        assert r"/\S*[A-Za-z0-9" + "\\u00C0-\\u024F" + r"]\S*/g" in (ROOT / "app/static/js" / js).read_text(encoding="utf-8")


def test_dot_point_cards_drop_the_marks_and_full_cards_show_them(app):
    cards = K.build([("", "Firstly, we must act / *now*. Our planet cannot wait.")], "dots")
    assert "/" not in cards[0]["body"] and "*" not in cards[0]["body"]
    c = join_as(app, students(app, 1)[0])
    sid = new_speech(c, "free", "Marks", speech="We must act / *now*. Our planet cannot wait.")
    pr = c.get(f"/me/cards/speech/{sid}/print?mode=full").text
    assert '<strong class="dm-stress">now</strong>' in pr and 'aria-label="pause"' in pr
    reh = c.get(f"/me/prep/speeches/{sid}/rehearse").text
    assert '<strong class="dm-stress">now</strong>' in reh


# ---------- the teleprompter ----------

def test_the_teleprompter_shows_the_whole_speech_with_its_marks(app):
    c = join_as(app, students(app, 1)[0])
    sid = new_speech(c, "persuasive", "Prompter", hook="Imagine a *quiet* school.", call="Vote yes / today.")
    page = c.get(f"/me/prep/speeches/{sid}/rehearse?view=prompter").text
    assert "data-prompter" in page and "data-rehearse" not in page
    assert '<strong class="dm-stress">quiet</strong>' in page and "Vote yes" in page
    assert re.search(r'data-words="(\d+)"', page).group(1) == str(P.words("Imagine a *quiet* school. Vote yes / today."))
    assert 'aria-current="page">Teleprompter' in page
    cards = c.get(f"/me/prep/speeches/{sid}/rehearse?view=nonsense").text
    assert "data-rehearse" in cards and "data-prompter" not in cards


# ---------- a goal after each rehearsal ----------

def test_a_goal_set_after_rehearsing_is_shown_until_it_is_ticked_off(app, coord):
    me = students(app, 1)[0]
    c = join_as(app, me)
    sid = new_speech(c, "free", "Goals", speech="Our school should plant more trees.")
    r = c.post(f"/me/prep/speeches/{sid}/goal", {"pick": "Slow down", "goal": ""}, follow_redirects=False)
    assert r.status_code == 303
    assert "Working on:</strong> Slow down" in c.get(f"/me/prep/speeches/{sid}").text
    assert "Your goal this time:</strong> Slow down" in c.get(f"/me/prep/speeches/{sid}/rehearse").text
    assert "is working on:</strong> Slow down" in coord.get(f"/debating/prep/speeches/{sid}").text
    # Typing your own wins over a pick, and a new goal ticks off the old one.
    c.post(f"/me/prep/speeches/{sid}/goal", {"pick": "Speak louder", "goal": "  Look at the   back row  "})
    gs = db_rows(app, "SELECT goal, done_at FROM speech_goal WHERE speech_id = ? ORDER BY id", (sid,))
    assert [g["goal"] for g in gs] == ["Slow down", "Look at the back row"] and gs[0]["done_at"] and not gs[1]["done_at"]
    gid = db_one(app, "SELECT id FROM speech_goal WHERE speech_id = ? AND done_at IS NULL", (sid,))["id"]
    c.post(f"/me/prep/speeches/{sid}/goal/{gid}/done")
    page = c.get(f"/me/prep/speeches/{sid}").text
    assert "Working on:" not in page and "Goals ticked off: Look at the back row · Slow down" in page
    assert c.post(f"/me/prep/speeches/{sid}/goal", {"goal": "   "}).status_code == 400
    assert c.post(f"/me/prep/speeches/{sid}/goal", {"goal": "x" * 500}).status_code in (200, 303)
    assert len(db_one(app, "SELECT goal FROM speech_goal WHERE speech_id = ? ORDER BY id DESC LIMIT 1", (sid,))["goal"]) == P.GOAL_MAX


def test_goals_belong_to_the_speech_writer_and_go_when_the_student_is_erased(app):
    a, b = students(app, 2)
    ca, cb = join_as(app, a), join_as(app, b)
    sid = new_speech(ca, "free", "Mine", speech="Words.")
    assert cb.post(f"/me/prep/speeches/{sid}/goal", {"goal": "Hijack"}).status_code == 403
    ca.post(f"/me/prep/speeches/{sid}/goal", {"goal": "Breathe"})
    gid = db_one(app, "SELECT id FROM speech_goal WHERE speech_id = ?", (sid,))["id"]
    assert cb.post(f"/me/prep/speeches/{sid}/goal/{gid}/done").status_code == 403
    other = new_speech(cb, "free", "Theirs", speech="Words.")
    assert cb.post(f"/me/prep/speeches/{other}/goal/{gid}/done").status_code == 404     # a goal from another speech
    from app.retention import erase_student
    with app.state.db.write(SYSTEM) as w:
        counts = erase_student(w, a)
    assert counts["speech_goal"] == 1 and not db_rows(app, "SELECT id FROM speech_goal WHERE student_id = ?", (a,))


# ---------- Word ----------

def test_the_speech_downloads_as_a_word_document_with_its_marks(app, coord):
    me, other = students(app, 2)
    c = join_as(app, me)
    sid = new_speech(c, "persuasive", "Trees & <Shade>", hook="Imagine a *quiet* playground.", position="We need trees / now.",
                     call="Plant one this term.")
    r = c.get(f"/me/prep/speeches/{sid}/speech.docx")
    assert r.status_code == 200 and r.headers["content-type"].startswith("application/vnd.openxmlformats")
    assert 'filename="Trees-Shade.docx"' in r.headers["content-disposition"]
    doc = Document(io.BytesIO(r.content))
    text = [p.text for p in doc.paragraphs]
    assert "Trees & <Shade>" in text and "Hook" in text and "Call to action" in text and "First reason" not in text   # empty parts left out
    hook = next(p for p in doc.paragraphs if p.text == "Imagine a quiet playground.")
    assert [r.text for r in hook.runs if r.bold] == ["quiet"]
    assert any(p.text == "We need trees / now." for p in doc.paragraphs)
    assert any(p.text.startswith("Delivery marks:") for p in doc.paragraphs)
    assert coord.get(f"/debating/prep/speeches/{sid}/speech.docx").status_code == 200
    assert join_as(app, other).get(f"/me/prep/speeches/{sid}/speech.docx").status_code == 403
