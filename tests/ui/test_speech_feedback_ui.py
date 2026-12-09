"""D-106 in a real browser: recording a rehearsal stays in the browser and can be played back, drafts compare with
marked changes, and a teacher's comment on a paragraph appears under that part for the student."""
import re

import pytest

from tests.ui.conftest import axe, login
from tests.ui.test_phase2_ui import join, q

pytestmark = pytest.mark.ui

# A microphone for the test: a quiet tone from Web Audio, so no real device or permission prompt is needed.
FAKE_MIC = """
navigator.mediaDevices.getUserMedia = async () => {
  const ctx = new AudioContext(), osc = ctx.createOscillator(), dest = ctx.createMediaStreamDestination();
  osc.connect(dest); osc.start(); return dest.stream;
};
"""


def speech(page, live, text, title="Feedback"):
    sid = q(live, "SELECT id FROM student WHERE active = 1 ORDER BY id DESC LIMIT 1")[0]["id"]
    join(page, live, sid)
    page.goto(live.url + "/me/prep")
    page.check("input[name=template_code][value=free]")
    page.fill("#stt", title)
    page.click("button:has-text('Start writing')")
    page.wait_for_url(re.compile(r"/me/prep/speeches/\d+$"), wait_until="commit")
    page.wait_for_selector("[data-coach-ready]")
    page.fill("textarea[name=sec_speech]", text)
    return int(re.search(r"/speeches/(\d+)", page.url).group(1))


def test_a_recording_plays_back_in_the_browser_and_only_ticks_are_sent(page, live):
    page.add_init_script(FAKE_MIC)
    sid = speech(page, live, "We should plant trees.")
    page.goto(live.url + f"/me/prep/speeches/{sid}/rehearse")
    rec = page.locator("[data-recorder]")
    rec.wait_for(state="visible")
    posts = []
    page.on("request", lambda r: posts.append((r.url, r.post_data or "")) if r.method == "POST" else None)
    page.click("[data-rec-start]")
    page.wait_for_selector("[data-recorder][data-state=recording]")
    page.wait_for_timeout(600)
    page.click("[data-rec-stop]")
    page.wait_for_selector("[data-rec-result]:not([hidden])")
    assert page.get_attribute("[data-rec-audio]", "src").startswith("blob:")
    assert page.get_attribute("[data-rec-save]", "href").startswith("blob:")
    assert page.input_value("[data-rec-flag]") == "1"
    assert "Record again" in page.inner_text("[data-rec-start]")
    assert not axe(page, "rehearse_recorded")
    page.check("input[name=tick][value=pace]")
    page.click("#goal button[type=submit]")
    page.wait_for_url(re.compile(rf"/me/prep/speeches/{sid}$"))
    assert "you ticked 1 of 7" in page.inner_text("[data-last-review]") and "recorded" in page.inner_text("[data-last-review]")
    assert posts and all("blob" not in body and "audio" not in body for _, body in posts)      # the recording itself was never sent
    # Deleting it clears the player.
    page.goto(live.url + f"/me/prep/speeches/{sid}/rehearse")
    page.click("[data-rec-start]")
    page.wait_for_selector("[data-recorder][data-state=recording]")
    page.click("[data-rec-stop]")
    page.wait_for_selector("[data-rec-result]:not([hidden])")
    page.click("[data-rec-discard]")
    assert page.locator("[data-rec-result]").is_hidden() and page.input_value("[data-rec-flag]") == "0"


def test_drafts_compare_and_a_teacher_comment_reaches_the_student(page, live, browser):
    sid = speech(page, live, "We should plant trees.\n\nShade matters on hot days.", "Drafts UI")
    page.fill("#dlabel", "First go")
    page.click("button:has-text('Save as a draft')")
    page.wait_for_selector("a:has-text('Drafts and compare (1)')")      # the page posts back to itself: wait for the new one
    page.fill("textarea[name=sec_speech]", "We must plant many trees.\n\nShade matters on hot days.")
    page.click("button:has-text('Save as a draft')")
    page.wait_for_selector("a:has-text('Drafts and compare (2)')")
    page.click("a:has-text('Drafts and compare (2)')")
    page.wait_for_selector("[data-compare]")
    page.select_option("#cmp-a", label="First go")
    page.click("button:has-text('Compare')")
    page.wait_for_selector("[data-compare] del")
    assert "should" in page.inner_text("[data-compare] del") and "must" in page.inner_text("[data-compare] ins")
    assert not axe(page, "speech_drafts_compare")
    # The teacher comments on the second paragraph.
    ctx = browser.new_context(viewport={"width": 1280, "height": 900})
    staff = ctx.new_page()
    login(staff, live)
    staff.goto(live.url + f"/debating/prep/speeches/{sid}")
    staff.click("summary:has-text('Comment on the speech')")
    staff.select_option("select[name=para]", "1")
    staff.fill("textarea[name=body]", "Give a temperature here.")
    staff.click("button:has-text('Add comment')")
    staff.wait_for_selector(".t-comments")
    staff.select_option("#rb-structure", "4")
    staff.click("button:has-text('Save scores and comment')")
    staff.wait_for_load_state()
    assert not axe(staff, "speech_staff_feedback")
    ctx.close()
    page.goto(live.url + f"/me/prep/speeches/{sid}")
    assert "On “Shade matters on hot days.”" in page.inner_text(".t-comments")
    assert "4 / 5" in page.inner_text("[data-teacher-feedback]")
