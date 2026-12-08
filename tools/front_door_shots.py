"""Screenshots of the front door, the sign-in pages, the staff dashboard and a student's page (docs/design/front-door.md).

  python tools/front_door_shots.py before|after

Starts the platform on demo data (fake people only) in a temporary folder and captures each page at 1366×657 (a
school laptop's browser window) and 1920×1080 into docs/design/img/front-door/<label>-<page>-<size>.png.
"""
from __future__ import annotations

import os
import socket
import sys
import tempfile
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
OUT = ROOT / "docs" / "design" / "img" / "front-door"
SIZES = {"1366": (1366, 657), "1920": (1920, 1080)}
FALLBACK_CHROMIUM = "/opt/pw-browsers/chromium"


def main(label: str) -> None:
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
        for size, (w, h) in SIZES.items():
            def shot(pg, name):
                pg.wait_for_load_state("networkidle")
                pg.wait_for_timeout(700)
                pg.screenshot(path=str(OUT / f"{label}-{name}-{size}.png"))
            ctx = b.new_context(viewport={"width": w, "height": h})
            ctx.add_init_script("localStorage.setItem('soc-session-primer-seen', '1')")
            pg = ctx.new_page()
            for name, path in (("front", "/"), ("join", "/join"), ("login", "/login")):
                pg.goto(url + path); shot(pg, name)
            pg.goto(url + "/login"); pg.select_option("#who", "coordinator"); pg.fill("#pp", COORD_PASS)
            pg.click("button[type=submit]:has-text('Sign in')"); shot(pg, "dashboard")
            ctx.close()
            ctx = b.new_context(viewport={"width": w, "height": h})
            pg = ctx.new_page()
            pg.goto(url + "/s/" + code); shot(pg, "me")
            ctx.close()
        b.close()
    srv.should_exit = True
    print("written to", OUT)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "after")
