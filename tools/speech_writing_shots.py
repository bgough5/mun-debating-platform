"""Screenshots of the speech-writing tools (D-105, D-106) for design review.

  python tools/speech_writing_shots.py

Starts the platform on demo data (fake people only) in a temporary folder, writes one speech as a demo student, and
captures each page at 1366×768 into docs/design/img/speech-writing/<page>.png: the structure choice, the writing page
with the coach's check for each part, the teleprompter, Rehearse's record and review section, drafts compared, and
the teacher's view with a comment and scores.
"""
from __future__ import annotations

import os
import re
import socket
import sys
import tempfile
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
OUT = ROOT / "docs" / "design" / "img" / "speech-writing"
FALLBACK_CHROMIUM = "/opt/pw-browsers/chromium"
SPEECH = {
    "hook": "Why do our playgrounds turn into ovens every February? Last summer, the asphalt behind the library was too hot to sit on / by recess.",
    "position": "Our school should plant *twenty* shade trees before next summer.",
    "point1": "Trees cool the ground beneath them, and according to our science teacher a shaded surface can be many degrees cooler than bare asphalt.",
    "point2": "Students who can sit in the shade stay outside, play together and come back to class ready to learn.",
    "point3": "We all share this playground, and planting trees is something every class can help with.",
    "counter": "Some people say trees are expensive. But a tree planted this year will shade students for fifty years.",
    "call": "So sign the petition at the library today, and help us plant the first tree / *together*.",
}


def main() -> None:
    import uvicorn
    from playwright.sync_api import sync_playwright
    from app.main import create_app
    from tests.conftest import COORD_PASS, make_settings

    app = create_app(make_settings(Path(tempfile.mkdtemp())))
    s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
    srv = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning"))
    threading.Thread(target=srv.run, daemon=True).start()
    while not srv.started:
        time.sleep(0.05)
    url = f"http://127.0.0.1:{port}"
    with app.state.db.read() as conn:
        code = conn.execute("SELECT login_code FROM student WHERE deleted_at IS NULL AND active = 1 AND login_code != '' "
                            "ORDER BY id LIMIT 1").fetchone()[0]
    OUT.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        try:
            b = p.chromium.launch()
        except Exception:
            b = p.chromium.launch(executable_path=os.environ.get("PW_CHROMIUM", FALLBACK_CHROMIUM))
        ctx = b.new_context(viewport={"width": 1366, "height": 768})
        pg = ctx.new_page()

        def shot(name, full=False):
            pg.wait_for_load_state("networkidle")
            pg.wait_for_timeout(600)
            pg.screenshot(path=str(OUT / f"{name}.png"), full_page=full)

        pg.goto(url + "/join"); pg.fill("input[name=code]", code); pg.click("button[type=submit]")
        pg.wait_for_url(re.compile(r"/me$"))
        pg.goto(url + "/me/prep"); pg.locator("#h-newspeech").scroll_into_view_if_needed(); shot("structures")
        pg.check("input[name=template_code][value=persuasive]"); pg.fill("#stt", "Shade for our playground")
        pg.click("button:has-text('Start writing')"); pg.wait_for_url(re.compile(r"/me/prep/speeches/\d+$"))
        sid = int(re.search(r"/speeches/(\d+)", pg.url).group(1))
        for k, v in list(SPEECH.items())[:3]:
            pg.fill(f"#sec-{k}", v)
        pg.click("button:has-text('Save as a draft')"); pg.wait_for_selector("a:has-text('Drafts and compare (1)')")
        for k, v in SPEECH.items():
            pg.fill(f"#sec-{k}", v.replace("Our school should plant", "We must plant") if k == "position" else v)
        pg.click("button:has-text('Save as a draft')"); pg.wait_for_selector("a:has-text('Drafts and compare (2)')")
        shot("writing", full=True)
        pg.locator(".coach-parts").scroll_into_view_if_needed(); shot("coach-each-part")
        pg.goto(url + f"/me/prep/speeches/{sid}/rehearse?view=prompter")
        pg.locator("[data-prompter-window]").evaluate("e => e.scrollTop = 120"); shot("teleprompter")
        pg.goto(url + f"/me/prep/speeches/{sid}/rehearse"); pg.locator("#goal").scroll_into_view_if_needed(); shot("after-rehearsing")
        with app.state.db.read() as conn:
            ids = [r[0] for r in conn.execute("SELECT id FROM speech_version WHERE speech_id = ? ORDER BY id", (sid,))]
        pg.goto(url + f"/me/prep/speeches/{sid}/drafts?a={ids[0]}&b={ids[1]}"); shot("drafts-compare", full=True)
        ctx.close()
        ctx = b.new_context(viewport={"width": 1366, "height": 768})
        pg = ctx.new_page()
        pg.goto(url + "/login"); pg.select_option("#who", "coordinator"); pg.fill("#pp", COORD_PASS)
        pg.click("button[type=submit]:has-text('Sign in')"); pg.wait_for_load_state("networkidle")
        pg.goto(url + f"/debating/prep/speeches/{sid}")
        pg.click("summary:has-text('Comment on hook')"); pg.fill("#cb-hook", "Great image. Can you give the temperature?")
        pg.click("#cb-hook >> xpath=ancestor::form//button"); pg.wait_for_selector(".t-comments")
        pg.select_option("#rb-structure", "4"); pg.select_option("#rb-language", "4")
        pg.click("button:has-text('Save scores and comment')"); pg.wait_for_load_state("networkidle")
        shot("teacher-view", full=True)
        ctx.close()
        b.close()
    srv.should_exit = True
    print("Saved to", OUT)


if __name__ == "__main__":
    main()
