"""D-106: drafts to save, compare and go back to; a teacher's comments on each part or paragraph with a rubric for the
written speech; and the ticks a student gives themselves after a rehearsal (the recording never reaches the server)."""
import re

from app.db import SYSTEM
from app.modules.debating import prep as P
from tests.api.helpers import join_as
from tests.conftest import db_one, db_rows


def students(app, n):
    return [r["id"] for r in db_rows(app, "SELECT id FROM student WHERE active = 1 ORDER BY id LIMIT ?", (n,))]


def new_speech(c, code="persuasive", title="Uniforms", **sections):
    r = c.post("/me/prep/speeches", {"template_code": code, "title": title}, follow_redirects=False)
    sid = int(re.search(r"/me/prep/speeches/(\d+)", r.headers["location"]).group(1))
    if sections:
        write(c, sid, title, **sections)
    return sid


def write(c, sid, title="Uniforms", **sections):
    c.post(f"/me/prep/speeches/{sid}", {"title": title, "target_seconds": "120", **{f"sec_{k}": v for k, v in sections.items()}})


# ---------- drafts ----------

def test_diff_words_marks_what_was_added_and_cut():
    d = P.diff_words("We should plant trees now.", "We must plant many trees now.")
    assert ("cut", "should") in d and ("add", "must") in d and ("add", " many") in d
    assert "".join(t for op, t in d if op != "add") == "We should plant trees now."
    assert "".join(t for op, t in d if op != "cut") == "We must plant many trees now."
    assert P.diff_words("", "") == []


def test_save_compare_and_go_back_to_a_draft(app):
    c = join_as(app, students(app, 1)[0])
    sid = new_speech(c, "free", "Trees", speech="We should plant trees.")
    # The button sits in the speech form: what's in the box is saved, then copied as a draft.
    r = c.post(f"/me/prep/speeches/{sid}/drafts", {"title": "Trees", "target_seconds": "120", "sec_speech": "We should plant trees now.",
                                                   "label": "  First   go "}, follow_redirects=False)
    assert r.status_code == 303
    v1 = db_one(app, "SELECT * FROM speech_version WHERE speech_id = ?", (sid,))
    assert v1["label"] == "First go" and "trees now" in v1["sections"]
    write(c, sid, "Trees", speech="We must plant many trees now, for shade.")
    c.post(f"/me/prep/speeches/{sid}/drafts", {})                                # no label: numbered
    assert [v["label"] for v in db_rows(app, "SELECT label FROM speech_version WHERE speech_id = ? ORDER BY id", (sid,))] == ["First go", "Draft 2"]
    page = c.get(f"/me/prep/speeches/{sid}/drafts?a={v1['id']}&b=now").text
    assert "<title>Drafts: Trees" in page and "From First go to Now" in page
    assert "<del><span class=\"visually-hidden\">[cut] </span>should</del>" in page and "[added] </span>must" in page
    assert "Drafts and compare (2)" in c.get(f"/me/prep/speeches/{sid}").text
    # Going back keeps what's there now as a draft.
    write(c, sid, "Trees", speech="Something else entirely.")
    c.post(f"/me/prep/speeches/{sid}/drafts/{v1['id']}/restore")
    assert "trees now" in db_one(app, "SELECT sections FROM prep_speech WHERE id = ?", (sid,))["sections"]
    last = db_one(app, "SELECT * FROM speech_version WHERE speech_id = ? ORDER BY id DESC LIMIT 1", (sid,))
    assert last["label"] == "Before going back to First go" and "Something else" in last["sections"]
    # An unknown pair falls back to the newest draft and now; a draft can be deleted.
    assert "From Before going back to First go to Now" in c.get(f"/me/prep/speeches/{sid}/drafts?a=999&b=zzz").text
    c.post(f"/me/prep/speeches/{sid}/drafts/{last['id']}/delete")
    assert len(db_rows(app, "SELECT id FROM speech_version WHERE speech_id = ? AND deleted_at IS NULL", (sid,))) == 2


def test_drafts_are_private_and_capped(app, coord):
    a, b = students(app, 2)
    ca, cb = join_as(app, a), join_as(app, b)
    sid = new_speech(ca, "free", "Mine", speech="Words.")
    ca.post(f"/me/prep/speeches/{sid}/drafts", {})
    vid = db_one(app, "SELECT id FROM speech_version WHERE speech_id = ?", (sid,))["id"]
    assert cb.get(f"/me/prep/speeches/{sid}/drafts").status_code == 403
    assert cb.post(f"/me/prep/speeches/{sid}/drafts/{vid}/restore").status_code == 403
    other = new_speech(cb, "free", "Theirs", speech="Words.")
    assert cb.post(f"/me/prep/speeches/{other}/drafts/{vid}/restore").status_code == 404
    page = coord.get(f"/debating/prep/speeches/{sid}/drafts").text                 # a teacher can read them, not change them
    assert "Draft 1" in page and "Go back to this" not in page and "/restore" not in page
    for _ in range(P.MAX_VERSIONS - 1):
        ca.post(f"/me/prep/speeches/{sid}/drafts", {})
    assert ca.post(f"/me/prep/speeches/{sid}/drafts", {}).status_code == 400


def test_an_empty_drafts_page_says_what_to_do(app):
    c = join_as(app, students(app, 1)[0])
    sid = new_speech(c, "free", "Nothing yet")
    page = c.get(f"/me/prep/speeches/{sid}/drafts").text
    assert "No drafts saved yet." in page and "Save as a draft" in page


# ---------- a teacher's comments and scores ----------

def test_a_teacher_comments_on_a_part_and_a_paragraph_and_scores_the_speech(app, coord):
    me = students(app, 1)[0]
    c = join_as(app, me)
    sid = new_speech(c, "persuasive", "Shade", hook="Imagine a playground with no shade.\n\nNow imagine forty degrees.",
                     position="We need trees.")
    page = coord.get(f"/debating/prep/speeches/{sid}").text
    assert 'name="para"' in page and "2: Now imagine forty degrees." in page        # the hook has two paragraphs
    assert page.count('name="section_key"') == 2                                    # only written parts take comments
    r = coord.post(f"/debating/prep/speeches/{sid}/comments", {"section_key": "hook", "para": "1", "body": "Give the city a name."},
                   follow_redirects=False)
    assert r.status_code == 303 and "#c" in r.headers["location"]
    coord.post(f"/debating/prep/speeches/{sid}/comments", {"section_key": "position", "para": "", "body": "Clear. Say it twice."})
    assert coord.post(f"/debating/prep/speeches/{sid}/comments", {"section_key": "hook", "para": "7", "body": "x"}).status_code == 400
    assert coord.post(f"/debating/prep/speeches/{sid}/comments", {"section_key": "nope", "body": "x"}).status_code == 400
    assert coord.post(f"/debating/prep/speeches/{sid}/comments", {"section_key": "hook", "body": "  "}).status_code == 400
    coord.post(f"/debating/prep/speeches/{sid}", {"rb_structure": "4", "rb_language": "3", "staff_comment": "A strong start."})
    mine = c.get(f"/me/prep/speeches/{sid}").text
    assert "On “Now imagine forty degrees.”" in mine and "Give the city a name." in mine and "Clear. Say it twice." in mine
    assert "Your teacher's scores" in mine and "4 / 5" in mine and "Clear parts that build on each other" in mine
    assert "A strong start." in mine and "Ideas and evidence" not in mine                      # unscored criteria aren't shown
    assert coord.post(f"/debating/prep/speeches/{sid}", {"rb_structure": "9"}).status_code == 400
    cid = db_one(app, "SELECT id FROM speech_comment WHERE body = 'Clear. Say it twice.'")["id"]
    coord.post(f"/debating/prep/speeches/{sid}/comments/{cid}/delete")
    assert "Clear. Say it twice." not in c.get(f"/me/prep/speeches/{sid}").text


def test_students_cannot_comment_or_score(app):
    a, b = students(app, 2)
    ca, cb = join_as(app, a), join_as(app, b)
    sid = new_speech(ca, "free", "Mine", speech="Words.")
    assert cb.post(f"/debating/prep/speeches/{sid}/comments", {"section_key": "speech", "body": "Mean"}).status_code in (401, 403)
    assert ca.post(f"/debating/prep/speeches/{sid}", {"rb_structure": "5"}).status_code in (401, 403)
    assert not db_rows(app, "SELECT id FROM speech_comment WHERE speech_id = ?", (sid,))


# ---------- self-review after a rehearsal ----------

def test_ticks_after_a_rehearsal_are_saved_with_a_goal_and_shown_on_the_speech(app, coord):
    c = join_as(app, students(app, 1)[0])
    sid = new_speech(c, "free", "Ticks", speech="Words to say.")
    page = c.get(f"/me/prep/speeches/{sid}/rehearse").text
    assert "data-recorder" in page and "never sent to the platform" in page and page.count('name="tick"') == len(P.REVIEW_TICKS)
    r = c.post(f"/me/prep/speeches/{sid}/review", {"tick": ["pace", "ending", "bogus"], "recorded": "1",
                                                   "pick": "Slow down", "goal": ""}, follow_redirects=False)
    assert r.status_code == 303
    rv = db_one(app, "SELECT * FROM speech_review WHERE speech_id = ?", (sid,))
    assert rv["ticks"] == '["ending", "pace"]' and rv["recorded"] == 1
    assert db_one(app, "SELECT goal FROM speech_goal WHERE speech_id = ?", (sid,))["goal"] == "Slow down"
    mine = c.get(f"/me/prep/speeches/{sid}").text
    assert "you ticked 2 of 7" in mine and "recorded" in mine and "i paused after my main points" in mine
    assert "ticked 2 of 7" in coord.get(f"/debating/prep/speeches/{sid}").text
    c.post(f"/me/prep/speeches/{sid}/review", {})                                  # ticks alone, no goal: fine
    assert len(db_rows(app, "SELECT id FROM speech_review WHERE speech_id = ?", (sid,))) == 2


def test_erasing_a_student_takes_their_drafts_reviews_and_the_comments_on_their_speeches(app, coord):
    me = students(app, 1)[0]
    c = join_as(app, me)
    sid = new_speech(c, "free", "Gone", speech="Words.")
    c.post(f"/me/prep/speeches/{sid}/drafts", {})
    c.post(f"/me/prep/speeches/{sid}/review", {"tick": "pace"})
    coord.post(f"/debating/prep/speeches/{sid}/comments", {"section_key": "speech", "body": "About them."})
    from app.retention import erase_student
    with app.state.db.write(SYSTEM) as w:
        counts = erase_student(w, me)
    assert counts["speech_version"] == 1 and counts["speech_review"] == 1 and counts["speech_comment"] == 1
    for t in ("speech_version", "speech_review", "speech_comment"):
        assert not db_rows(app, f"SELECT id FROM {t} WHERE speech_id = ?", (sid,)), t


def test_the_speech_list_flags_any_teacher_feedback(app, coord):
    c = join_as(app, students(app, 1)[0])
    sid = new_speech(c, "free", "Flagged", speech="Words.")
    assert "teacher's feedback" not in c.get("/me/prep").text
    coord.post(f"/debating/prep/speeches/{sid}/comments", {"section_key": "speech", "body": "Good start."})
    assert "teacher's feedback" in c.get("/me/prep").text
