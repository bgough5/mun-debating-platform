"""Design system (D-058): every text/background pair the interface uses meets WCAG 2.2 AA,
and the CSS uses exactly the token values that were checked."""
import re
from pathlib import Path

import pytest

from app.web.design import PAIRS, TOKENS, contrast

CSS = (Path(__file__).resolve().parents[1] / "app" / "static" / "css" / "app.css").read_text(encoding="utf-8")


def _root_vars() -> dict:
    root = re.search(r":root\s*\{(.*?)\}", CSS, re.S).group(1)
    return {k: v.upper() for k, v in re.findall(r"--([a-z0-9-]+)\s*:\s*(#[0-9A-Fa-f]{6})", root)}


def test_css_tokens_match_checked_values():
    css = _root_vars()
    assert {k: v.upper() for k, v in TOKENS.items()} == {k: css.get(k) for k in TOKENS}


@pytest.mark.parametrize("fg,bg,minimum,where", PAIRS, ids=[f"{p[0]}-on-{p[1]}" for p in PAIRS])
def test_pair_meets_aa(fg, bg, minimum, where):
    ratio = contrast(TOKENS[fg], TOKENS[bg])
    assert ratio >= minimum, f"{fg} on {bg} ({where}) is {ratio:.2f}:1, needs {minimum}:1"


def test_contrast_maths():
    assert round(contrast("#000000", "#FFFFFF"), 1) == 21.0
    assert round(contrast("#777777", "#FFFFFF"), 2) == 4.48       # the classic just-fails grey


def test_no_raw_colours_outside_tokens():
    """Colours in the stylesheet come from the tokens, so the contrast test covers what users see."""
    body = re.sub(r":root\s*\{.*?\}", "", CSS, count=1, flags=re.S)
    raw = sorted(set(re.findall(r"#[0-9A-Fa-f]{6}\b|#[0-9A-Fa-f]{3}\b", body)))
    assert raw == []


@pytest.mark.parametrize("name", ["area-mun.css", "area-debating.css", "area-people.css"])
def test_the_area_stylesheets_use_only_tokens(name):
    """The Carnival facelift's three area stylesheets (9 Dec 2026) take every colour from the app.css tokens."""
    area = (Path(__file__).resolve().parents[1] / "app" / "static" / "css" / name).read_text(encoding="utf-8")
    assert re.findall(r"#[0-9A-Fa-f]{6}|#[0-9A-Fa-f]{3}", area) == []
    defined = set(re.findall(r"--([a-z0-9-]+):", CSS))
    local = set(re.findall(r"--([a-z0-9-]+):", area))
    assert set(re.findall(r"var\(--([a-z0-9-]+)", area)) <= defined | local


def test_the_board_uses_only_tokens():
    """The board (D-092) has its own stylesheet; it takes every colour from the same tokens."""
    board = (Path(__file__).resolve().parents[1] / "app" / "static" / "css" / "board.css").read_text(encoding="utf-8")
    assert re.findall(r"#[0-9A-Fa-f]{6}\b|#[0-9A-Fa-f]{3}\b", board) == []
    # Set by board.js, not colours: a tally bar's width, the scroll's height, the spotlight's centre and radius.
    used = set(re.findall(r"var\(--([a-z0-9-]+)", board)) - {"w", "h", "sx", "sy", "sr"}
    defined = set(re.findall(r"--([a-z0-9-]+):", CSS))
    assert used <= defined, used - defined


def test_the_session_uses_only_tokens():
    """The Session (D-101) has its own stylesheet; its colours come from the same tokens."""
    css = (Path(__file__).resolve().parents[1] / "app" / "static" / "css" / "session.css").read_text(encoding="utf-8")
    assert re.findall(r"#[0-9A-Fa-f]{6}\b|#[0-9A-Fa-f]{3}\b", css) == []
    used = set(re.findall(r"var\(--([a-z0-9-]+)", css)) - {"p", "secs", "n", "fx-n", "fx-ink", "fx-strike", "fx-land"}   # set by script: a clause's chance on its dial, the summit timer, a talk group's columns (session-talks.js), the motion timings (session-fx.js)
    defined = set(re.findall(r"--([a-z0-9-]+):", CSS))
    assert used <= defined, used - defined


def test_the_game_pages_keep_the_classic_base_stylesheet():
    """The Carnival facelift restyles the platform, never the game: The Session, the projector board and the Play solo
    board load app-classic.css (app.css frozen before the facelift) instead of app.css, and nothing else loads it."""
    root = Path(__file__).resolve().parents[1] / "app"
    classic = (root / "static" / "css" / "app-classic.css").read_text(encoding="utf-8")
    body = re.sub(r":root\s*\{.*?\}", "", classic, count=1, flags=re.S)
    assert re.findall(r"#[0-9A-Fa-f]{6}\b|#[0-9A-Fa-f]{3}\b", body) == []          # colours only in its own :root
    games = {"modules/sim/templates/sim/_session_head.html", "modules/sim/templates/sim/play_game.html",
             "modules/chair/templates/chair/board.html"}
    loaders = {p.relative_to(root).as_posix() for p in root.rglob("*.html") if "app-classic.css" in p.read_text(encoding="utf-8")}
    assert loaders == games
    for g in games:
        assert "/static/css/app.css" not in (root / g).read_text(encoding="utf-8"), g
    defined = set(re.findall(r"--([a-z0-9-]+):", classic))
    for name, script_set in (("session.css", {"p", "secs", "n", "fx-n", "fx-ink", "fx-strike", "fx-land"}),
                             ("board.css", {"w", "h", "sx", "sy", "sr"})):
        used = set(re.findall(r"var\(--([a-z0-9-]+)", (root / "static" / "css" / name).read_text(encoding="utf-8"))) - script_set
        assert used <= defined, (name, used - defined)
