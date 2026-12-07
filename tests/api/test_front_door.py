"""The front door and the staff dashboard (charter of 8 Dec 2026): `/` is The Session's title screen with one primary
action, the club's ways in and a quiet staff door; staff land on a three-zone dashboard; a student's page puts The
Session first. Earlier builds' leftovers are gone from the front door but their pages still work."""
import html as H
import re

from tests.api.helpers import join_as
from tests.conftest import Client, db_one, login_coordinator


def _title_and_h1(text: str):
    title = H.unescape(re.search(r"<title>(.*?)</title>", text, re.S).group(1)).split(" — SOC")[0].strip()
    h1 = re.sub(r"\s+", " ", H.unescape(re.sub(r"<[^>]+>", "", re.search(r"<h1[^>]*>(.*?)</h1>", text, re.S).group(1)))).strip()
    return title, h1


def test_the_front_door_is_a_game_title_screen(client):
    r = client.get("/")
    assert r.status_code == 200
    t = r.text
    title, h1 = _title_and_h1(t)
    assert title == h1 == "The Session"
    assert 'class="board-body session-body"' in t and 'data-page="title"' in t          # The Session's own look and script
    # one primary action, and it goes straight to a ready-made first session (no htmx boost into a standalone page)
    assert t.count("s-btn huge") == 1
    assert re.search(r'<a class="s-btn huge" id="s-play" href="/session/new\?quick=1" hx-boost="false">Play The Session', t)
    # the club's ways in, and one quiet staff door
    assert 'href="/join"' in t and 'href="/session/account"' in t and "data-primer" in t
    assert re.search(r'<a href="/login"[^>]*>Staff &amp; classes</a>', r.content.decode()) and t.count('href="/login"') == 1
    # earlier builds' leftovers left the front door
    for gone in ('href="/practice-game"', 'href="/play"', 'href="/me/sim"', "Classic practice game", "Quick vote"):
        assert gone not in t, gone


def test_the_leftovers_still_work_from_their_new_places(client, app):
    assert client.get("/practice-game").status_code == 200
    assert client.get("/play").status_code == 200
    me = join_as(app, db_one(app, "SELECT id FROM student WHERE active = 1 ORDER BY id LIMIT 1")["id"])
    page = me.get("/me").text
    more = page[page.index('id="h-solo"'):]
    assert "More practice" in more and 'href="/play"' in more and 'href="/me/sim"' in more and 'href="/practice-game"' in more
    assert me.get("/me/sim").status_code == 200


def test_quick_start_opens_on_the_briefing(client):
    t = client.get("/session/new?quick=1").text
    assert 'data-quick-pack="comet_halcyon"' in t and re.search(r'data-quick-iso3="[A-Z]{3}"', t) and "Choose your own" in t
    assert "data-quick-pack" not in client.get("/session/new").text


def test_staff_land_on_their_dashboard_with_three_zones(app):
    c = login_coordinator(Client(app, base_url="http://testserver").__enter__())
    t = c.get("/").text
    title, h1 = _title_and_h1(t)
    assert title == h1 == "Dashboard"
    for h in ("Start something", "In progress", "The Session"):
        assert re.search(rf"<h2[^>]*>.*?{h}</h2>", t), h
    assert 'href="/start"' in t and 'href="/session/results"' in t and 'href="/session/accounts"' in t
    assert re.search(r'href="/session" hx-boost="false">Play it yourself', t)
    assert "data-primer" not in t and "s-btn huge" not in t                          # not the game screen
    # the login form's default next is the front door, which for staff is this dashboard
    assert 'name="next" value="/"' in Client(app, base_url="http://testserver").__enter__().get("/login").text


def test_a_student_sees_the_session_first_on_their_page(app):
    st = db_one(app, "SELECT id FROM student WHERE active = 1 ORDER BY id LIMIT 1")["id"]
    me = join_as(app, st)
    assert me.get("/", follow_redirects=False).headers["location"] == "/me"
    t = me.get("/me").text
    assert t.index('class="session-panel"') < t.index("My delegations")
    assert 'href="/session/new?quick=1" hx-boost="false"' in t and "Continue" not in t[t.index("session-panel"):t.index("Your class work")]
    from tests.api.test_session import api
    j = api(me, {"do": "new", "pack": "comet_halcyon", "iso3": "FRA", "length": "quick", "difficulty": "easy"}).json()
    t = me.get("/me").text
    panel = t[t.index("session-panel"):t.index("Your class work")]
    assert "Continue" in panel and f'href="{j["url"]}"' in panel and "as France" in panel
    assert 'href="/session/new" hx-boost="false"' in panel           # a returning player chooses their own


def test_the_session_title_screen_offers_staff_their_way_back(app):
    c = login_coordinator(Client(app, base_url="http://testserver").__enter__())
    t = c.get("/session").text
    assert "Back to your dashboard" in t and 'href="/login"' not in t and 'href="/join"' not in t
