"""Routes for the prep studio (D-076, D-077): students' cases, rebuttals and speech drafts; the teacher's view to score them."""
from __future__ import annotations

import json

from fastapi import APIRouter, Depends, Request
from fastapi.responses import Response

from app.db import one, rows
from app.errors import UserError
from app.modules.debating import classroom as R
from app.modules.debating import prep as P
from app.util import display_name
from app.web.auth import require_staff, require_student, staff_class_ids
from app.web.http import form_data, form_int, redirect
from app.web.templating import render

router = APIRouter()


# ---------- students ----------

@router.get("/me/prep")
def prep_home(request: Request, sess=Depends(require_student)):
    sid = sess.actor.id
    with request.app.state.db.read() as conn:
        motions = rows(conn, "SELECT id, motion, level FROM motion_bank WHERE deleted_at IS NULL ORDER BY level, motion")
        ctx = {"cases": P.cases_for(conn, sid), "speeches": P.speeches_for(conn, sid), "template_groups": P.grouped_templates(conn),
               "results": R.student_results(conn, sid), "levels": [(lv, [m for m in motions if m["level"] == lv]) for lv in ("junior", "middle", "senior")],
               "practice": one(conn, "SELECT COUNT(*) AS n FROM practice_speech WHERE student_id = ? AND deleted_at IS NULL", (sid,))["n"]}
        from app.modules.debating import team as T
        ctx["teams"] = T.my_runs(conn, sid)
    # Carry on where you left off (D-087): whatever was saved last, a speech or a case.
    latest = sorted([("speech", s) for s in ctx["speeches"]] + [("case", c) for c in ctx["cases"]], key=lambda x: x[1]["updated_at"], reverse=True)
    ctx["last"] = latest[0] if latest else None
    return render(request, "debating/prep_home.html", {"title": "Prep and practise", **ctx})


@router.get("/me/team/{run_id}")
def team_page(request: Request, run_id: int, sess=Depends(require_student)):
    from app.modules.debating import team as T
    with request.app.state.db.read() as conn:
        ctx = T.team_view(conn, request.state.actor.id, run_id)
    return render(request, "debating/team.html", {"title": f"Your team: {ctx['side_name']}", **ctx})


@router.post("/me/prep/cases")
def case_create(request: Request, sess=Depends(require_student), form=Depends(form_data)):
    with request.app.state.db.write(request.state.actor) as w:
        cid = P.create_case(w, sess.actor.id, form_int(form.get("motion_id")), form.get("motion") or "", form.get("side") or "")
    return redirect(f"/me/prep/cases/{cid}", "Case started. Begin with your team line, then your arguments.")


@router.get("/me/prep/cases/{case_id}")
def case_page(request: Request, case_id: int, sess=Depends(require_student)):
    with request.app.state.db.read() as conn:
        case = P.get_case(conn, request.state.actor, case_id)
        ctx = P.case_view(conn, case)
        from app.modules.debating import team as T
        team = T.team_for_case(conn, request.state.actor.id, case)
    words = P.words(case["speech_text"])
    return render(request, "debating/prep_case.html", {"title": f"{ctx['side_label']} case: {case['motion']}", **ctx, "team": team,
                                                        "speech_words": words, "speech_seconds": round(words / P.WPM * 60)})


@router.post("/me/prep/cases/{case_id}")
def case_header(request: Request, case_id: int, sess=Depends(require_student), form=Depends(form_data)):
    with request.app.state.db.write(request.state.actor) as w:
        case = P.get_case(w.conn, request.state.actor, case_id)
        P.save_header(w, case, form)
    if form.get("autosave") == "1":
        from fastapi.responses import Response
        return Response(status_code=204)
    return redirect(f"/me/prep/cases/{case_id}#{'speech' if 'speech_text' in form else 'setup'}", "Saved.")


@router.post("/me/prep/cases/{case_id}/points")
def case_point(request: Request, case_id: int, sess=Depends(require_student), form=Depends(form_data)):
    with request.app.state.db.write(request.state.actor) as w:
        case = P.get_case(w.conn, request.state.actor, case_id)
        pid = P.save_point(w, case, form)
    return redirect(f"/me/prep/cases/{case_id}#p{pid}", "Saved.")


@router.post("/me/prep/cases/{case_id}/points/{point_id}/delete")
def case_point_delete(request: Request, case_id: int, point_id: int, sess=Depends(require_student)):
    with request.app.state.db.write(request.state.actor) as w:
        case = P.get_case(w.conn, request.state.actor, case_id)
        P.delete_point(w, case, point_id)
    return redirect(f"/me/prep/cases/{case_id}", "Removed.")


@router.post("/me/prep/cases/{case_id}/delete")
def case_delete(request: Request, case_id: int, sess=Depends(require_student)):
    with request.app.state.db.write(request.state.actor) as w:
        case = P.get_case(w.conn, request.state.actor, case_id)
        w.soft_delete("prep_case", case["id"])
    return redirect("/me/prep", "Case deleted.")


@router.post("/me/prep/speeches")
def speech_create(request: Request, sess=Depends(require_student), form=Depends(form_data)):
    with request.app.state.db.write(request.state.actor) as w:
        sp = P.create_speech(w, sess.actor.id, form.get("template_code") or "", form.get("title") or "")
    return redirect(f"/me/prep/speeches/{sp}", "Speech started. Each box has a prompt: write in your own words.")


@router.get("/me/prep/speeches/{speech_id}")
def speech_page(request: Request, speech_id: int, sess=Depends(require_student)):
    with request.app.state.db.read() as conn:
        sp = P.get_speech(conn, request.state.actor, speech_id)
        ctx = P.speech_view(conn, sp)
        ctx["goal"] = P.current_goal(conn, sp["id"])
        ctx["done_goals"] = [g for g in P.goals(conn, sp["id"]) if g["done_at"]][:5]
        ctx.update(_feedback(conn, sp))
    return render(request, "debating/prep_speech.html", {"title": f"Speech: {sp['title']}", **ctx})


def _feedback(conn, sp: dict) -> dict:
    """What a student (or teacher) sees about a speech besides the words: drafts, comments, scores, self-reviews (D-106)."""
    return {"n_versions": len(P.versions(conn, sp["id"])), "comments": P.comments(conn, sp["id"]),
            "score_rows": P.score_rows(conn, sp), "reviews": P.reviews(conn, sp["id"])}


@router.post("/me/prep/speeches/{speech_id}")
def speech_save(request: Request, speech_id: int, sess=Depends(require_student), form=Depends(form_data)):
    with request.app.state.db.write(request.state.actor) as w:
        sp = P.get_speech(w.conn, request.state.actor, speech_id)
        P.save_speech(w, sp, form)
    if form.get("autosave") == "1":                       # the page saved itself while the student typed (D-087)
        from fastapi.responses import Response
        return Response(status_code=204)
    return redirect(f"/me/prep/speeches/{speech_id}", "Saved.")


@router.get("/me/prep/speeches/{speech_id}/rehearse")
def speech_rehearse(request: Request, speech_id: int, view: str = "cards", sess=Depends(require_student)):
    with request.app.state.db.read() as conn:
        sp = P.get_speech(conn, request.state.actor, speech_id)
        ctx = P.speech_view(conn, sp)
        ctx["goal"] = P.current_goal(conn, sp["id"])
    view = view if view in ("cards", "prompter") else "cards"
    return render(request, "debating/prep_rehearse.html", {"title": f"Rehearse: {sp['title']}", "view": view,
                                                           "goal_picks": P.GOAL_PICKS, "goal_max": P.GOAL_MAX,
                                                           "review_ticks": P.REVIEW_TICKS, **ctx})


@router.post("/me/prep/speeches/{speech_id}/review")
def speech_review(request: Request, speech_id: int, sess=Depends(require_student), form=Depends(form_data)):
    """After a rehearsal (D-106): the ticks the student gives themselves, and a goal for next time. No recording."""
    with request.app.state.db.write(request.state.actor) as w:
        sp = P.get_speech(w.conn, request.state.actor, speech_id)
        P.save_review(w, sp, form)
    return redirect(f"/me/prep/speeches/{speech_id}", "Saved. Your ticks and goal are on the speech, ready for next time.")


# ---------- drafts (D-106) ----------

@router.post("/me/prep/speeches/{speech_id}/drafts")
def draft_save(request: Request, speech_id: int, sess=Depends(require_student), form=Depends(form_data)):
    with request.app.state.db.write(request.state.actor) as w:
        sp = P.get_speech(w.conn, request.state.actor, speech_id)
        if any(k.startswith("sec_") for k in form.keys()):        # the button sits in the speech form: save the words first
            P.save_speech(w, sp, form)
            sp = P.get_speech(w.conn, request.state.actor, speech_id)
        P.save_version(w, sp, form.get("label") or "")
    return redirect(f"/me/prep/speeches/{speech_id}", "Draft saved. Keep writing: you can compare or go back to it any time.")


def _drafts_page(request: Request, speech_id: int, a: str, b: str, staff: bool):
    with request.app.state.db.read() as conn:
        sp = P.get_speech(conn, request.state.actor, speech_id)
        vs = P.versions(conn, sp["id"])
        ids = {str(v["id"]) for v in vs} | {"now"}
        b = b if b in ids else "now"
        a = a if a in ids and a != b else (str(vs[0]["id"]) if vs and str(vs[0]["id"]) != b else ("now" if b != "now" else ""))
        cmp_ = P.compare(conn, sp, a, b) if a else None
        st = _owner(conn, sp["student_id"]) if staff else None
    base = f"/debating/prep/speeches/{speech_id}" if staff else f"/me/prep/speeches/{speech_id}"
    return render(request, "debating/prep_drafts.html", {"title": f"Drafts: {sp['title']}", "speech": sp, "versions": vs,
                                                          "cmp": cmp_, "base": base, "staff": staff, "student": st})


@router.get("/me/prep/speeches/{speech_id}/drafts")
def drafts_page(request: Request, speech_id: int, a: str = "", b: str = "now", sess=Depends(require_student)):
    return _drafts_page(request, speech_id, a, b, staff=False)


@router.post("/me/prep/speeches/{speech_id}/drafts/{version_id}/restore")
def draft_restore(request: Request, speech_id: int, version_id: int, sess=Depends(require_student)):
    with request.app.state.db.write(request.state.actor) as w:
        sp = P.get_speech(w.conn, request.state.actor, speech_id)
        P.restore_version(w, sp, version_id)
    return redirect(f"/me/prep/speeches/{speech_id}", "Back to that draft. What you had before is saved as a draft too.")


@router.post("/me/prep/speeches/{speech_id}/drafts/{version_id}/delete")
def draft_delete(request: Request, speech_id: int, version_id: int, sess=Depends(require_student)):
    with request.app.state.db.write(request.state.actor) as w:
        sp = P.get_speech(w.conn, request.state.actor, speech_id)
        w.soft_delete("speech_version", P.get_version(w.conn, sp, version_id)["id"])
    return redirect(f"/me/prep/speeches/{speech_id}/drafts", "Draft deleted.")


@router.post("/me/prep/speeches/{speech_id}/goal")
def speech_goal(request: Request, speech_id: int, sess=Depends(require_student), form=Depends(form_data)):
    """One thing to work on next time (D-105), set after a rehearsal."""
    with request.app.state.db.write(request.state.actor) as w:
        sp = P.get_speech(w.conn, request.state.actor, speech_id)
        P.set_goal(w, sp, form.get("goal") or form.get("pick") or "")
    return redirect(f"/me/prep/speeches/{speech_id}", "Goal saved. It will be waiting when you rehearse this speech again.")


@router.post("/me/prep/speeches/{speech_id}/goal/{goal_id}/done")
def speech_goal_done(request: Request, speech_id: int, goal_id: int, sess=Depends(require_student)):
    with request.app.state.db.write(request.state.actor) as w:
        sp = P.get_speech(w.conn, request.state.actor, speech_id)
        P.finish_goal(w, sp, goal_id)
    return redirect(f"/me/prep/speeches/{speech_id}", "Goal ticked off. Well done.")


def _docx(conn, sp: dict) -> Response:
    """The speech as a Word document (D-105), for the student who wrote it or a teacher who can see them."""
    import re
    from app.exports import speech_docx
    goal = P.current_goal(conn, sp["id"])
    data = speech_docx(P.speech_view(conn, sp), goal["goal"] if goal else "")
    name = re.sub(r"[^A-Za-z0-9]+", "-", sp["title"]).strip("-")[:60] or "speech"
    return Response(data, media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                    headers={"Content-Disposition": f'attachment; filename="{name}.docx"'})


@router.get("/me/prep/speeches/{speech_id}/speech.docx")
def speech_export(request: Request, speech_id: int, sess=Depends(require_student)):
    with request.app.state.db.read() as conn:
        return _docx(conn, P.get_speech(conn, request.state.actor, speech_id))


@router.get("/me/prep/speeches/{speech_id}/cards")
def speech_cards(request: Request, speech_id: int, sess=Depends(require_student)):
    return redirect(f"/me/cards/speech/{speech_id}")


# ---------- cue cards (D-087): any speech as printable, cut-out cards ----------

@router.get("/me/cards/{kind}/{sid}")
def cards_page(request: Request, kind: str, sid: int, mode: str = "dots", sess=Depends(require_student)):
    from app.modules.debating import cuecards as K
    with request.app.state.db.read() as conn:
        ctx = K.cards_for(conn, request.state.actor, kind, sid, mode)
    return render(request, "debating/cards.html", {**ctx, "speech_title": ctx["title"], "title": f"Cue cards: {ctx['title']}", "modes": K.MODES})


@router.post("/me/cards/{kind}/{sid}")
def cards_save(request: Request, kind: str, sid: int, sess=Depends(require_student), form=Depends(form_data)):
    from app.modules.debating import cuecards as K
    mode = form.get("mode") if form.get("mode") in K.MODES else "dots"
    with request.app.state.db.write(request.state.actor) as w:
        if form.get("op") == "rebuild":
            K.rebuild(w, request.state.actor, kind, sid, mode)
            msg = "Cards made fresh from your speech."
        else:
            K.save_cards(w, request.state.actor, kind, sid, mode, form)
            msg = "Cards saved."
    return redirect(f"/me/cards/{kind}/{sid}?mode={mode}", msg)


@router.get("/me/cards/{kind}/{sid}/print")
def cards_print(request: Request, kind: str, sid: int, mode: str = "dots", size: str = "normal", sess=Depends(require_student)):
    from app.modules.debating import cuecards as K
    with request.app.state.db.read() as conn:
        ctx = K.cards_for(conn, request.state.actor, kind, sid, mode)
    ctx["cards"] = K.fit_for_print(ctx["cards"], ctx["mode"], size == "large")
    for c in ctx["cards"]:
        c["paras"] = c["body"].split("\n\n")
    return render(request, "debating/cards_print.html", {**ctx, "speech_title": ctx["title"], "title": f"Print cue cards: {ctx['title']}",
                                                          "large": size == "large", "modes": K.MODES})


@router.get("/me/cards/{kind}/{sid}/rehearse")
def cards_rehearse(request: Request, kind: str, sid: int, mode: str = "dots", sess=Depends(require_student)):
    """Rehearse from the cue cards themselves, one card at a time against the clock (D-088)."""
    from app.modules.debating import cuecards as K
    with request.app.state.db.read() as conn:
        ctx = K.cards_for(conn, request.state.actor, kind, sid, mode)
        target = K.target_seconds(conn, kind, sid, ctx["sections"])
    for c in ctx["cards"]:
        c["paras"] = c["body"].split("\n\n")
    return render(request, "debating/cards_rehearse.html", {**ctx, "speech_title": ctx["title"], "target": target,
                                                             "title": f"Rehearse: {ctx['title']}"})


@router.post("/me/prep/speeches/{speech_id}/delete")
def speech_delete(request: Request, speech_id: int, sess=Depends(require_student)):
    with request.app.state.db.write(request.state.actor) as w:
        sp = P.get_speech(w.conn, request.state.actor, speech_id)
        w.soft_delete("prep_speech", sp["id"])
    return redirect("/me/prep", "Speech deleted.")


# ---------- staff ----------

def _check_class(conn, actor, class_id: int) -> dict:
    ids = staff_class_ids(conn, actor)
    if ids is not None and class_id not in ids:
        raise UserError("You aren't assigned to that class.", 403)
    c = one(conn, "SELECT * FROM class WHERE id = ? AND deleted_at IS NULL", (class_id,))
    if not c:
        raise UserError("That class doesn't exist.", 404)
    return c


@router.get("/debating/runs/{run_id}/teams")
def run_teams(request: Request, run_id: int, sess=Depends(require_staff)):
    """Both sides' preparation for a class debate, with a comment to each team (D-088)."""
    from app.modules.debating import team as T
    with request.app.state.db.read() as conn:
        run = R.get_run(conn, request.state.actor, run_id)
        if run["kind"] != "debate":
            raise UserError("Teams are for class debates.", 404)
        teams = [T.side_view(conn, run, side) for side in ("aff", "neg")]
    return render(request, "debating/run_teams.html", {"title": f"Teams' preparation: {run['title']}", "run": run, "teams": teams})


@router.post("/debating/runs/{run_id}/teams")
def run_teams_comment(request: Request, run_id: int, sess=Depends(require_staff), form=Depends(form_data)):
    side = form.get("side")
    if side not in ("aff", "neg"):
        raise UserError("Choose a team.")
    comment = (form.get("comment") or "").strip()
    if len(comment) > 2000:
        raise UserError("Keep the comment under 2,000 characters.")
    with request.app.state.db.write(request.state.actor) as w:
        run = R.get_run(w.conn, request.state.actor, run_id)
        w.update("class_run", run["id"], {f"team_comment_{side}": comment}, R.ch(run["id"]), action="team_comment")
    return redirect(f"/debating/runs/{run_id}/teams", "Comment saved. The team sees it on their team page.")


@router.get("/debating/prep")
def class_prep(request: Request, class_id: int | None = None, who: str = "", sess=Depends(require_staff)):
    """Preparation for a saved group, a year level, everyone this person can see, or (as before) a class (D-088)."""
    from app.modules.people.routes import visible_students
    actor = request.state.actor
    with request.app.state.db.read() as conn:
        if class_id is not None:
            cls = _check_class(conn, actor, class_id)
            return render(request, "debating/prep_class.html", {"title": f"Student preparation: {cls['name']}", "cls": cls,
                                                                "students": P.class_overview(conn, class_id)})
        kind, _, value = who.partition(":")
        if kind == "group" and value.isdigit():
            from app.modules.people.groups import get_group
            g = get_group(conn, actor, int(value))
            students, label = [st for st in visible_students(conn, actor) if st["id"] in g["members"]], g["name"]
        elif kind == "year" and value.isdigit():
            students, label = visible_students(conn, actor, year=value), f"Year {value}"
        elif kind == "all":
            students, label = visible_students(conn, actor), "Everyone"
        else:
            return redirect("/debating#h-prep", "Choose a group or a year level to see their preparation.")
        rows_ = P.overview(conn, [{"id": st["id"], "first_name": st["first_name"], "last_initial": st["last_initial"]} for st in students])
    return render(request, "debating/prep_class.html", {"title": f"Student preparation: {label}", "cls": None, "students": rows_})


def _owner(conn, student_id: int) -> dict:
    st = one(conn, "SELECT s.*, c.name AS class_name FROM student s JOIN class c ON c.id = s.class_id WHERE s.id = ?", (student_id,))
    st["name"] = display_name(st["first_name"], st["last_initial"])
    return st


@router.get("/debating/prep/cases/{case_id}")
def staff_case(request: Request, case_id: int, sess=Depends(require_staff)):
    with request.app.state.db.read() as conn:
        case = P.get_case(conn, request.state.actor, case_id)
        ctx = P.case_view(conn, case)
        st = _owner(conn, case["student_id"])
    return render(request, "debating/prep_case_staff.html", {"title": f"{st['name']}: {ctx['side_label']} case", "student": st, **ctx})


@router.post("/debating/prep/cases/{case_id}")
def staff_case_save(request: Request, case_id: int, sess=Depends(require_staff), form=Depends(form_data)):
    with request.app.state.db.write(request.state.actor) as w:
        case = P.get_case(w.conn, request.state.actor, case_id)
        P.staff_score(w, case, form)
    return redirect(f"/debating/prep/cases/{case_id}", "Scores and comment saved. The student sees them on their case.")


@router.get("/debating/prep/speeches/{speech_id}")
def staff_speech(request: Request, speech_id: int, sess=Depends(require_staff)):
    with request.app.state.db.read() as conn:
        sp = P.get_speech(conn, request.state.actor, speech_id)
        ctx = P.speech_view(conn, sp)
        st = _owner(conn, sp["student_id"])
        ctx["goal"] = P.current_goal(conn, sp["id"])
        ctx.update(_feedback(conn, sp))
        ctx["rubric"] = P.speech_rubric(conn)
        ctx["scores"] = json.loads(sp.get("staff_scores") or "{}")
        for s in ctx["sections"]:
            s["paras"] = P.paras(s["text"])
    return render(request, "debating/prep_speech_staff.html", {"title": f"{st['name']}: {sp['title']}", "student": st, **ctx})


@router.get("/debating/prep/speeches/{speech_id}/drafts")
def staff_drafts_page(request: Request, speech_id: int, a: str = "", b: str = "now", sess=Depends(require_staff)):
    return _drafts_page(request, speech_id, a, b, staff=True)


@router.post("/debating/prep/speeches/{speech_id}/comments")
def staff_speech_comment(request: Request, speech_id: int, sess=Depends(require_staff), form=Depends(form_data)):
    actor = request.state.actor
    with request.app.state.db.write(actor) as w:
        sp = P.get_speech(w.conn, actor, speech_id)
        cid = P.add_comment(w, sp, actor.id if actor.kind == "staff" else None, form)
    return redirect(f"/debating/prep/speeches/{speech_id}#c{cid}", "Comment added. The student sees it under that part of their speech.")


@router.post("/debating/prep/speeches/{speech_id}/comments/{comment_id}/delete")
def staff_speech_comment_delete(request: Request, speech_id: int, comment_id: int, sess=Depends(require_staff)):
    with request.app.state.db.write(request.state.actor) as w:
        sp = P.get_speech(w.conn, request.state.actor, speech_id)
        P.delete_comment(w, sp, comment_id)
    return redirect(f"/debating/prep/speeches/{speech_id}", "Comment removed.")


@router.get("/debating/prep/speeches/{speech_id}/speech.docx")
def staff_speech_export(request: Request, speech_id: int, sess=Depends(require_staff)):
    with request.app.state.db.read() as conn:
        return _docx(conn, P.get_speech(conn, request.state.actor, speech_id))


@router.post("/debating/prep/speeches/{speech_id}")
def staff_speech_save(request: Request, speech_id: int, sess=Depends(require_staff), form=Depends(form_data)):
    with request.app.state.db.write(request.state.actor) as w:
        sp = P.get_speech(w.conn, request.state.actor, speech_id)
        P.staff_speech_scores(w, sp, form)
    return redirect(f"/debating/prep/speeches/{speech_id}", "Scores and comment saved. The student sees them on their speech.")
