"""The front door in a browser (charter of 8 Dec 2026): a student is playing The Session within two clicks, the title
screen fits a school laptop's window, and the staff door is in view."""
import pytest

from tests.ui.conftest import axe

pytestmark = pytest.mark.ui


@pytest.mark.parametrize("w,h", [(1366, 657), (1536, 753), (1920, 969)])
def test_the_front_door_fits_and_shows_both_doors(browser, live, w, h):
    ctx = browser.new_context(viewport={"width": w, "height": h})
    pg = ctx.new_page()
    pg.goto(live.url + "/")
    for sel in ("a[href='/club/mun']", "a[href='/club/debating']", "a[href='/login']"):
        box = pg.locator(sel).bounding_box()
        assert box and box["y"] >= 0 and box["y"] + box["height"] <= h, (sel, box)
    assert pg.evaluate("document.scrollingElement.scrollHeight") <= h + 1
    for path in ("/", "/club/mun", "/club/debating"):
        pg.goto(live.url + path)
        assert pg.evaluate("document.scrollingElement.scrollHeight") <= h + 1, path
        if w == 1366:
            bad = axe(pg, "front_door" + path.replace("/", "_"))
            assert bad == [], (path, [(v["id"], v["impact"], v["targets"]) for v in bad])
    ctx.close()


def test_a_guest_is_playing_within_three_clicks(browser, live):
    """Door, Play The Session, Take your seat (the charter's two clicks became three with the two doors, 8 Dec)."""
    ctx = browser.new_context(viewport={"width": 1366, "height": 657})
    pg = ctx.new_page()
    pg.goto(live.url + "/")
    pg.click("a[href='/club/mun']")                                             # click 1
    pg.click("a[href='/session/new?quick=1']")                                  # click 2
    pg.wait_for_selector("#s-begin:visible")
    pg.click("#s-begin")                                                        # click 3
    pg.wait_for_url("**/session/guest/**")
    pg.wait_for_selector("#b-map")
    pg.goto(live.url + "/session")                                              # the title screen shows the game to continue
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
