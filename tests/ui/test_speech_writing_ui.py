"""D-105 in a real browser: the structure check for each part, the delivery-mark buttons, the teleprompter, and
setting a goal after a rehearsal."""
import re

import pytest

from tests.ui.conftest import axe
from tests.ui.test_phase2_ui import join, q

pytestmark = pytest.mark.ui


def start(page, live, code, title):
    sid = q(live, "SELECT id FROM student WHERE active = 1 ORDER BY id DESC LIMIT 1")[0]["id"]
    join(page, live, sid)
    page.goto(live.url + "/me/prep")
    page.check(f"input[name=template_code][value={code}]")
    page.fill("#stt", title)
    page.click("button:has-text('Start writing')")
    page.wait_for_url(re.compile(r"/me/prep/speeches/\d+$"), wait_until="commit")
    page.wait_for_selector("[data-coach-ready] [data-coach]")
    return int(re.search(r"/speeches/(\d+)", page.url).group(1))


def test_each_part_says_what_it_usually_needs_and_marks_go_in_with_the_buttons(page, live):
    start(page, live, "persuasive", "Trees")
    page.fill("#sec-hook", "Why should we care about shade?")
    page.fill("#sec-call", "That is all from me.")
    page.wait_for_selector("[data-c-part] >> nth=0")
    parts = page.locator(".coach-parts li")
    hook = page.locator(".coach-parts li", has_text="Hook:")
    assert "part-done" in hook.get_attribute("class") and "rhetorical question" in hook.inner_text()
    call = page.locator(".coach-parts li", has_text="Call to action:")
    assert "part-todo" in call.get_attribute("class") and "Try call to action" in call.inner_text()
    assert "Not written yet" in page.locator(".coach-parts li", has_text="First reason:").inner_text()
    assert parts.count() == 6                                  # the parts of a persuasive speech that expect something
    assert page.inner_text('[data-c-n="check"]') == "1"        # only the written part that lacks one counts
    # Delivery marks: a pause where the cursor is, stress round the selected words; neither counts as a word.
    box = page.locator("#sec-hook")
    box.focus()
    page.evaluate("() => { const t = document.querySelector('#sec-hook'); t.setSelectionRange(t.value.length, t.value.length); }")
    page.click("[data-mark-pause]")
    assert box.input_value() == "Why should we care about shade? / "
    page.evaluate("() => { const t = document.querySelector('#sec-hook'); const i = t.value.indexOf('shade'); t.setSelectionRange(i, i + 5); }")
    page.click("[data-mark-stress]")
    assert box.input_value() == "Why should we care about *shade*? / "
    page.wait_for_function("document.querySelector('[data-count-for=sec-hook]').textContent === '6 words'")
    page.evaluate("() => { const t = document.querySelector('#sec-hook'); t.setSelectionRange(0, 0); }")
    page.click("[data-mark-stress]")
    assert box.input_value() == "Why should we care about *shade*? / "      # nothing selected: nothing changes
    assert "Select a word" in page.inner_text("[data-autosave-status]")
    assert not axe(page, "speech_structure_check")


def test_saving_and_leaving_at_once_still_keeps_the_writing(page, live):
    # A Save click followed straight away by leaving (a closed lid, a quick click elsewhere) must not lose the speech:
    # the form stays dirty until the save is answered, so leaving sends it with keepalive.
    sid = start(page, live, "free", "Leaving")
    page.fill("textarea[name=sec_speech]", "Kept even though I left at once.")
    dropped = []

    def drop_the_click_save(route):
        # The Save click's own request is lost (the lid shut while it was on its way); autosaves go through.
        if route.request.method == "POST" and "autosave" not in (route.request.post_data or "") and not dropped:
            dropped.append(1)
            route.abort()
        else:
            route.continue_()
    page.route(re.compile(rf"/me/prep/speeches/{sid}$"), drop_the_click_save)
    page.click("button:has-text('Save')", no_wait_after=True)
    page.wait_for_timeout(300)
    assert dropped
    page.goto(live.url + "/me")
    for _ in range(50):
        if "Kept even though" in q(live, "SELECT sections FROM prep_speech WHERE id = ?", (sid,))[0]["sections"]:
            break
        page.wait_for_timeout(100)
    assert "Kept even though" in q(live, "SELECT sections FROM prep_speech WHERE id = ?", (sid,))[0]["sections"]


def test_the_teleprompter_scrolls_at_a_speaking_pace_and_starts_the_timer(page, live):
    sid = start(page, live, "free", "Prompter")
    page.fill("textarea[name=sec_speech]", "\n\n".join(f"Paragraph {i}: our school needs more *trees* / and more shade for everyone." for i in range(40)))
    with page.expect_response(lambda r: r.request.method == "POST" and f"/speeches/{sid}" in r.url):
        page.click("button:has-text('Save')")
    page.goto(live.url + f"/me/prep/speeches/{sid}/rehearse?view=prompter")
    page.wait_for_selector("[data-prompter]")
    assert page.locator(".prompter-text .dm-stress").count() == 40
    win = page.locator("[data-prompter-window]")
    page.click("[data-prompter-speed='10']")
    assert page.inner_text("[data-prompter-wpm]") == "140"
    page.click("[data-prompter-play]")
    assert page.get_attribute("[data-practice]", "data-stage") == "speak"            # the timer started with it
    page.wait_for_function("document.querySelector('[data-prompter-window]').scrollTop > 20")
    page.locator("h1").click()                                                     # focus off the buttons, then Space pauses
    page.keyboard.press("Space")
    top = win.evaluate("e => e.scrollTop")
    page.wait_for_timeout(400)
    assert abs(win.evaluate("e => e.scrollTop") - top) <= 1
    assert page.get_attribute("[data-prompter-play]", "aria-pressed") == "false"
    assert page.inner_text("[data-prompter-label]") == "Carry on"
    page.click("[data-prompter-top]")
    assert win.evaluate("e => e.scrollTop") == 0
    assert not axe(page, "teleprompter")


def test_a_goal_set_after_rehearsing_waits_on_the_speech(page, live):
    sid = start(page, live, "free", "Goal")
    page.goto(live.url + f"/me/prep/speeches/{sid}/rehearse")
    page.check("input[name=pick][value='Pause after each main point']")
    page.click("#goal button[type=submit]")
    page.wait_for_url(re.compile(rf"/me/prep/speeches/{sid}$"))
    assert "Pause after each main point" in page.inner_text("[data-goal]")
    page.goto(live.url + f"/me/prep/speeches/{sid}/rehearse")
    assert "Pause after each main point" in page.inner_text("[data-goal]")
    assert not axe(page, "rehearse_with_goal")
