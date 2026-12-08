"""Home, first-run setup, staff sign-in, static information pages, and the Practice game link."""
from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, Depends, Request
from fastapi.responses import FileResponse, RedirectResponse

from app.config import REPO_ROOT
from app.db import one, rows, scalar
from app.errors import UserError
from app.util import check_passphrase, hash_passphrase
from app.web.auth import SESSION_COOKIE, create_session, login_throttle, revoke_devices
from app.web.http import redirect, form_data
from app.web.safety import safe_path
from app.web.templating import render

router = APIRouter()
MIN_PASSPHRASE = 10


def _set_session(resp, token: str):
    resp.set_cookie(SESSION_COOKIE, token, httponly=True, samesite="lax", max_age=60 * 60 * 24 * 120)
    return resp


def _club_page(request: Request, kind: str):
    """A club's own home: public, nothing stored. A signed-in student's button goes straight to their page in that club."""
    sess = request.state.session
    return render(request, f"core/club_{kind}.html", {
        "title": "Model UN" if kind == "mun" else "Debating", "student": bool(sess and sess.kind == "student"),
        "kicker": "South Oakleigh College", "ribbon": "The Session, and your class committee" if kind == "mun" else "Write it, rehearse it, say it"})


@router.get("/club/mun")
def club_mun(request: Request):
    return _club_page(request, "mun")


@router.get("/club/debating")
def club_debating(request: Request):
    return _club_page(request, "debating")


@router.get("/")
def home(request: Request):
    s = request.app.state.settings
    if not s.get("coordinator_hash"):
        return RedirectResponse("/setup", status_code=303)
    sess = request.state.session
    if sess and sess.kind == "student":
        return RedirectResponse("/me", status_code=303)
    if not sess:
        if request.app.state.settings.module_on("chair"):     # the front door: two doors, Model UN and Debating (8 Dec 2026)
            return render(request, "core/doors.html", {"title": "Debating & Model UN", "kicker": "South Oakleigh College",
                                                       "ribbon": "Which club are you here for?"})
        return render(request, "core/landing.html", {"title": "South Oakleigh Debating & Model UN"})
    db = request.app.state.db
    st = request.app.state.settings
    with db.read() as conn:
        from app.modules.core.resume import in_progress
        going = [x for x in in_progress(conn, sess.actor)
                 if st.module_on("debating" if x["kind"] != "mun" else "chair")]
        from app.modules.people.groups import saved_groups
        saved = saved_groups(conn, sess.actor)
        has_students = bool(scalar(conn, "SELECT 1 FROM student WHERE deleted_at IS NULL AND active = 1 LIMIT 1"))
        session_done = 0
        if st.module_on("chair"):
            from app.web.auth import staff_class_ids
            ids = staff_class_ids(conn, sess.actor)                 # the same students /session/results shows
            done = rows(conn, "SELECT st.class_id FROM campaign_save cs JOIN student st ON st.id = cs.student_id "
                              "WHERE cs.phase = 'done' AND cs.deleted_at IS NULL AND st.deleted_at IS NULL")
            session_done = sum(1 for r in done if ids is None or r["class_id"] in ids)
    return render(request, "core/dashboard.html", {"title": "Dashboard", "going": going, "saved": saved,
                                                   "has_students": has_students, "session_done": session_done})


@router.get("/setup")
def setup_form(request: Request):
    if request.app.state.settings.get("coordinator_hash"):
        return RedirectResponse("/login", status_code=303)
    return render(request, "core/setup.html", {"title": "First-run setup"})


@router.post("/setup")
def setup_save(request: Request, form=Depends(form_data)):
    s = request.app.state.settings
    if s.get("coordinator_hash"):
        raise UserError("Setup is already done. Sign in instead.", 409)
    p1, p2 = form.get("passphrase") or "", form.get("passphrase2") or ""
    if len(p1) < MIN_PASSPHRASE:
        raise UserError(f"Use a passphrase of at least {MIN_PASSPHRASE} characters, e.g. four random words.")
    if p1 != p2:
        raise UserError("The two passphrases don't match. Type the same passphrase twice.")
    s.set("coordinator_hash", hash_passphrase(p1))
    with request.app.state.db.read() as conn:
        token = create_session(conn, "coordinator")
        conn.commit()
    return _set_session(redirect("/welcome", "Coordinator passphrase set. You're signed in. Here is how to get started."), token)


@router.get("/login")
def login_form(request: Request, next: str = "/"):
    with request.app.state.db.read() as conn:
        staff = rows(conn, "SELECT id, name FROM staff WHERE active = 1 AND deleted_at IS NULL AND pass_hash != '' ORDER BY name")
    return render(request, "core/login.html", {"title": "Staff sign in", "staff": staff, "next": next})


@router.post("/login")
def login(request: Request, form=Depends(form_data)):
    who = form.get("who") or "coordinator"
    passphrase = form.get("passphrase") or ""
    nxt = safe_path(form.get("next"))
    # Per laptop as well as per account (S-2, D-083): wrong guesses on one laptop must not lock the
    # coordinator out everywhere. Each laptop is still limited to 5 tries a minute.
    key = f"login:{who}:{request.client.host if request.client else 'anon'}"
    wait = login_throttle.check(key)
    if wait:
        raise UserError(f"Too many wrong attempts. Wait {wait} seconds, then try again.", 429)
    s = request.app.state.settings
    with request.app.state.db.read() as conn:
        if who == "coordinator":
            ok = bool(s.get("coordinator_hash")) and check_passphrase(passphrase, s.get("coordinator_hash"))
            kind, staff_id = "coordinator", None
        else:
            st = one(conn, "SELECT * FROM staff WHERE id = ? AND active = 1 AND deleted_at IS NULL", (who,))
            ok = bool(st and st["pass_hash"]) and check_passphrase(passphrase, st["pass_hash"])
            kind, staff_id = "staff", (st["id"] if st else None)
        if not ok:
            login_throttle.fail(key)
            raise UserError("That passphrase isn't right. Check caps lock and try again.", 401)
        login_throttle.ok(key)
        token = create_session(conn, kind, staff_id=staff_id)
        conn.commit()
    return _set_session(redirect(nxt), token)


@router.post("/logout")
def logout(request: Request):
    sess = request.state.session
    if sess:
        with request.app.state.db.read() as conn:
            revoke_devices(conn, "id = ?", (sess.id,))
            conn.commit()
    resp = redirect("/", "Signed out.")
    resp.delete_cookie(SESSION_COOKIE)
    return resp


# ---------- Practice game (frozen v2, D-007) ----------

SOLO_BUILD = REPO_ROOT / "src" / "WhipCount_v2_solo_built.html"


@router.get("/practice-game")
def practice_game(request: Request):
    host = request.url.hostname or "localhost"
    return render(request, "core/practice_game.html", {"title": "Classic Whip Count", "host": host,
                                                       "solo_available": SOLO_BUILD.exists()})


@router.get("/practice-game/solo")
def practice_game_solo():
    if not SOLO_BUILD.exists():
        raise UserError("The offline build of the practice game isn't in this copy of the app.", 404)
    return FileResponse(str(SOLO_BUILD), media_type="text/html")


@router.get("/accessibility")
def accessibility(request: Request):
    return render(request, "core/accessibility.html", {"title": "Accessibility"})


@router.get("/privacy")
def privacy(request: Request):
    return render(request, "core/privacy.html", {"title": "Privacy"})


@router.get("/healthz")
def healthz(request: Request):
    with request.app.state.db.read() as conn:
        n = scalar(conn, "SELECT COUNT(*) FROM schema_migrations")
    return {"ok": True, "migrations": n, "dataset": request.app.state.settings.dataset}
