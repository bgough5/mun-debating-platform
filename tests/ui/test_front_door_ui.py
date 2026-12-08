"""The front door in a browser (charter of 8 Dec 2026): a student is playing The Session within two clicks, the title
screen fits a school laptop's window, and the staff door is in view."""
import pytest

from tests.ui.conftest import axe

pytestmark = pytest.mark.ui


@pytest.mark.parametrize("w,h", [(1366, 657), (1536, 753), (1920, 969)])
def test_the_front_door_fits_and_shows_every_way_in(browser, live, w, h):
    ctx = browser.new_context(viewport={"width": w, "height": h})
    pg = ctx.new_page()
    pg.goto(live.url + "/")
    for sel in ("#s-play", "a[href='/join']", "a[href='/session/account']", "button[data-primer]", "a[href='/login']"):
        box = pg.locator(sel).bounding_box()
        assert box and box["y"] >= 0 and box["y"] + box["height"] <= h, (sel, box)
    assert pg.locator("#s-continue").is_hidden()                    # nothing to continue yet
    assert pg.evaluate("document.scrollingElement.scrollHeight") <= h + 1
    if w == 1366:
        bad = axe(pg, "front_door")
        assert bad == [], [(v["id"], v["impact"], v["targets"]) for v in bad]
    ctx.close()


def test_a_student_is_playing_within_two_clicks(browser, live):
    ctx = browser.new_context(viewport={"width": 1366, "height": 657})
    pg = ctx.new_page()
    pg.goto(live.url + "/")
    pg.click("#s-play")                                                         # click 1
    pg.wait_for_selector("#s-begin:visible")
    assert pg.locator("[data-show='length']").inner_text() == "Quick" and pg.locator("[data-show='iso3']").inner_text() not in ("", "–")
    pg.click("#s-begin")                                                        # click 2
    pg.wait_for_url("**/session/guest/**")
    pg.wait_for_selector("#b-map")
    # back on the front door, the guest's game is there to continue
    pg.goto(live.url + "/")
    assert pg.locator("#s-continue").is_visible() and pg.locator("#s-guest-saves li").count() == 1
    ctx.close()


def test_choose_your_own_goes_back_to_the_first_step(browser, live):
    ctx = browser.new_context(viewport={"width": 1366, "height": 657})
    pg = ctx.new_page()
    pg.goto(live.url + "/session/new?quick=1")
    pg.click("button[data-restart]")
    assert pg.locator("[data-step='1']").is_visible()
    pg.click("[data-step='1'] [data-next]")                                    # the preset scenario is still chosen
    pg.wait_for_selector(".s-seat[aria-pressed='true']")
    ctx.close()
