"""The two doors (8 Dec 2026): `/` is Model UN and Debating, each club has a public home, a student chooses a club after
signing in (or carries it through a door), and their page leads with that club's tools."""
import html as H
import re

from tests.api.helpers import join_as
from tests.conftest import Client, db_one, login_coordinator, new_client


def _th(text: str):
    title = H.unescape(re.search(r"<title>(.*?)</title>", text, re.S).group(1)).split(" — SOC")[0].strip()
    h1 = re.sub(r"\s+", " ", H.unescape(re.sub(r"<[^>]+>", "", re.search(r"<h1[^>]*>(.*?)</h1>", text, re.S).group(1)))).strip()
    return title, h1


def _code(app):
    return db_one(app, "SELECT login_code FROM student WHERE active = 1 ORDER BY id LIMIT 1")["login_code"].lower()


def _signed_in(app, query=""):
    c = new_client(app)
    c.__enter__()
    r = c.post("/join" + query, {"code": _code(app)}, follow_redirects=False)
    return c, r


def test_the_front_door_has_two_equal_doors_and_a_staff_corner(client):
    t = client.get("/").content.decode()
    assert _th(t)[0] == _th(t)[1]
    doors = re.findall(r'<a class="s-door" href="(/club/[a-z]+)"[^>]*><h2>([^<]+)</h2>', t)
    assert doors == [("/club/mun", "Model UN"), ("/club/debating", "Debating")]
    assert re.search(r'<a href="/login"[^>]*>Staff &amp; classes</a>', t) and "/accessibility" in t and "/privacy" in t


def test_model_un_home_offers_the_session_and_class_model_un(client):
    t = client.get("/club/mun").text
    assert _th(t) == ("Model UN", "Model UN")
    assert 'href="/session/new?quick=1"' in t and 'href="/session"' in t and "Play The Session" in t
    assert 'href="/join?club=mun"' in t and "Class Model UN" in t


def test_debating_home_leads_with_signing_in_and_lists_what_is_inside(client):
    t = client.get("/club/debating").text
    assert _th(t) == ("Debating", "Debating")
    assert 'href="/join?club=debating"' in t
    for what in ("speech coach", "Cue cards", "cases and rebuttals", "Impromptu"):
        assert what in t, what
    assert client.get("/me/prep", follow_redirects=False).status_code in (303, 307, 401, 403)     # the tools are behind sign-in


def test_the_join_form_carries_the_club_and_ignores_a_bad_one(client):
    assert 'name="club" value="debating"' in client.get("/join?club=debating").text
    assert 'name="club"' not in client.get("/join?club=evil%22%3E").text


def test_signing_in_without_a_club_asks_which_one(app):
    c, r = _signed_in(app)
    assert r.status_code == 303 and r.headers["location"] == "/club/choose"
    t = c.get("/club/choose").text
    assert _th(t) == ("Which club today?", "Which club today?")
    assert 'href="/me?club=mun"' in t and 'href="/me?club=debating"' in t


def test_a_club_chosen_at_a_door_goes_straight_to_that_mode(app):
    c, r = _signed_in(app, "?club=debating")
    assert r.headers["location"] == "/me?club=debating"
    code = _code(app)
    c2 = new_client(app)
    c2.__enter__()
    assert c2.get(f"/s/{code}?club=mun", follow_redirects=False).headers["location"] == "/me?club=mun"


def test_an_invalid_club_is_ignored(app):
    c, r = _signed_in(app, "?club=nonsense")
    assert r.headers["location"] == "/club/choose"
    t = c.get("/me?club=%3Cscript%3E").text
    assert "<script>alert" not in t and "Choose a club" in t                      # no mode, a prompt to choose


def test_my_page_leads_with_the_chosen_clubs_tools(app):
    me = join_as(app, db_one(app, "SELECT id FROM student WHERE active = 1 ORDER BY id LIMIT 1")["id"])
    deb = me.get("/me?club=debating").text
    assert deb.index('id="h-speech"') < deb.index('id="h-session"') < deb.index("My delegations")
    assert "Write a speech" in deb and 'href="/me/prep"' in deb and "Switch to Model UN" in deb
    # remembered on the next visit, without the parameter
    assert 'id="h-speech"' in me.get("/me").text
    mun = me.get("/me?club=mun").text
    assert mun.index('id="h-session"') < mun.index("My delegations") < mun.index('id="h-deb"') and 'id="h-speech"' not in mun
    assert "Switch to Debating" in mun and 'href="/me/prep"' in mun               # debating tools stay reachable below
    assert me.get("/me?club=nonsense").text.count("Choose a club") in (0, 1)


def test_each_page_wears_its_clubs_colour():
    from starlette.requests import Request
    from app.web.templating import club_area

    def area(url, cookie=""):
        path, _, query = url.partition("?")
        headers = [(b"cookie", cookie.encode())] if cookie else []
        return club_area(Request({"type": "http", "path": path, "query_string": query.encode(), "headers": headers}))
    assert area("/me/cards/speech/1") == "deb" and area("/me/cards/case/2/print") == "deb"   # cue cards (9 Dec sweep)
    assert area("/me/cards/mun/3") == "mun"
    assert area("/mun/committees/1") == "mun" and area("/debating/prep") == "deb" and area("/people") is None
    assert area("/me?club=debating") == "deb" and area("/me", "soc_club=mun") == "mun" and area("/start?kind=speeches") == "deb"
