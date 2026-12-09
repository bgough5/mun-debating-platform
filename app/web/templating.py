"""Jinja2 setup and the shared `render` helper."""
from __future__ import annotations

from pathlib import Path

from fastapi import Request
from fastapi.responses import HTMLResponse
from jinja2 import ChoiceLoader, Environment, FileSystemLoader, select_autoescape
from markupsafe import Markup, escape

from app.web.icons import icon
from app.web.safety import safe_svg

APP_DIR = Path(__file__).resolve().parent.parent
TEMPLATE_DIRS = [APP_DIR / "templates"] + sorted(p for p in (APP_DIR / "modules").glob("*/templates"))

env = Environment(
    loader=ChoiceLoader([FileSystemLoader(str(d)) for d in TEMPLATE_DIRS]),
    autoescape=select_autoescape(["html", "xml"]),
    trim_blocks=True,
    lstrip_blocks=True,
)

# Stance is never shown by colour alone (spec §9): text + symbol + colour class.
STANCE = {
    "yes": ("Yes", "yes", "st-yes"), "abstain": ("Abstain", "abstain", "st-abs"), "no": ("No", "no", "st-no"),
    "absent": ("Absent", "unknown", "st-unk"), "unknown": ("Unknown", "unknown", "st-unk"),
}
POSITION = {2: "Strongly support", 1: "Support", 0: "Neutral / abstain", -1: "Oppose", -2: "Strongly oppose"}


QUALITY = {"sourced": ("Sourced", "evidence", "q-sourced"), "estimate": ("Estimate only", "warning", "q-estimate"),
           "unknown": ("Unknown", "unknown", "q-unknown")}


def quality_badge(q: str) -> Markup:
    """Evidence quality of a country's prediction (D-065): text and icon, never colour alone."""
    label, icon_name, cls = QUALITY.get(q or "unknown", QUALITY["unknown"])
    return Markup(f'<span class="badge {cls}">{icon(icon_name)} {escape(label)}</span>')


def stance_badge(vote: str) -> Markup:
    label, icon_name, cls = STANCE.get(vote, STANCE["unknown"])
    return Markup(f'<span class="badge {cls}">{icon(icon_name)} {escape(label)}</span>')


def position_label(pos) -> str:
    if pos is None:
        return "Note (no position)"
    try:
        return POSITION[int(round(float(pos)))]
    except (KeyError, ValueError, TypeError):
        return str(pos)


def pct(x, digits: int = 0) -> str:
    if x is None:
        return "—"
    return f"{100 * float(x):.{digits}f}%"


def num(x, digits: int = 2) -> str:
    if x is None:
        return "—"
    try:
        return f"{float(x):.{digits}f}"
    except (TypeError, ValueError):
        return str(x)


def short_time(iso: str | None) -> str:
    if not iso:
        return ""
    return iso.replace("T", " ")[:16]


def mmss(seconds) -> str:
    s = max(0, int(round(float(seconds or 0))))
    return f"{s // 60}:{s % 60:02d}"


from app.web.coach import coach_config  # noqa: E402  (the speech coach, D-100)
from app.web.delivery import marked as delivery_marks  # noqa: E402  (delivery marks, D-105)
env.globals.update(icon=icon, coach_config=coach_config)
env.filters.update(quality=quality_badge, stance=stance_badge, position=position_label, pct=pct, num=num, when=short_time, mmss=mmss,
                   safe_svg=safe_svg,    # stored flag markup: allowlisted SVG only (S-5, D-083)
                   delivery=delivery_marks)   # a speech with its "/" pauses and *stress* shown: escaped first (D-105)


def today_long() -> str:
    from datetime import datetime, timezone
    from app.util import now
    d = datetime.fromtimestamp(now(), timezone.utc)
    return f"{d.day} {d:%B %Y}"


def _ai_live(settings) -> bool:
    from app.ai import ai_live
    return ai_live(settings)


def _negotiation_label(settings) -> str:
    from app.ai import negotiation_label
    return negotiation_label(settings)


_MUN_AREA = ("/mun", "/chair", "/club/mun", "/me/committees", "/me/sim", "/me/cards/mun", "/live", "/floor")
_DEB_AREA = ("/debating", "/club/debating", "/me/prep", "/me/practice", "/me/cards", "/practice")   # after _MUN_AREA, so /me/cards/mun stays Model UN


def club_area(request: Request) -> str | None:
    """Which club's colour a page wears (Carnival facelift): "mun", "deb" or None. Decided from the route; a student's /me follows the
    club they chose (?club= or the remembered one) and /start follows the kind being set up."""
    path = request.url.path.rstrip("/") or "/"
    def under(prefixes):
        return any(path == p or path.startswith(p + "/") for p in prefixes)
    if under(_MUN_AREA):
        return "mun"
    if under(_DEB_AREA):
        return "deb"
    if path in ("/me", "/start"):
        club = request.query_params.get("club") or request.cookies.get("soc_club") if path == "/me" else request.query_params.get("kind")
        if club in ("mun", "unaa", "evatt"):
            return "mun"
        if club in ("debating", "debate", "speeches"):
            return "deb"
    return None


def render(request: Request, template: str, ctx: dict | None = None, status: int = 200,
           headers: dict | None = None) -> HTMLResponse:
    st = request.app.state
    session = getattr(request.state, "session", None)
    base = {
        "request": request,
        "session": session,
        "actor": session.actor if session else None,
        "csrf": getattr(request.state, "csrf", ""),
        "settings": st.settings,
        "demo": st.settings.is_demo,
        "modules": {m: st.settings.module_on(m) for m in ("mun", "chair", "debating", "people", "intelligence")},
        "flash": getattr(request.state, "flash", None),
        "req_path": request.url.path,
        "printed_on": today_long(),
        "ai_live": _ai_live(st.settings), "negotiation_label": _negotiation_label(st.settings),
        "hp": env.globals["page_help"](request.url.path) if "page_help" in env.globals else ("Help", []),
    }
    area = club_area(request)
    base.update(club_class=f"club-{area}" if area else "", club_label={"mun": "Model UN", "deb": "Debating"}.get(area))
    base.update(ctx or {})
    html = env.get_template(template).render(**base)
    resp = HTMLResponse(html, status_code=status, headers=headers)
    return resp
