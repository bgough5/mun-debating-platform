"""Run the platform:  python -m app [--demo] [--port 8080] [--host 0.0.0.0]

Students on the school Wi-Fi open http://<this laptop's IP>:8080/ (the front door: The Session, and Sign in with their code)
"""
from __future__ import annotations

import argparse

import uvicorn

from app.config import Settings
from app.web.net import local_ip


def main() -> None:
    ap = argparse.ArgumentParser(description="South Oakleigh Debating & MUN platform")
    ap.add_argument("--host", default="0.0.0.0")
    ap.add_argument("--port", type=int, default=8080)
    ap.add_argument("--demo", action="store_true", help="open the demo dataset (fake data only)")
    ap.add_argument("--data-dir", default=None, help="folder for databases, backups and local config")
    args = ap.parse_args()
    from app import beta
    b = beta.info()
    if beta.expired(b):
        print("  This beta copy of The Session ended on " + b["until"] + ". Please ask Ben Gough for a new one.")
        raise SystemExit(1)
    settings = Settings() if not args.data_dir else Settings(data_dir=__import__("pathlib").Path(args.data_dir))
    settings.load()
    if args.demo and settings.dataset != "demo":
        settings.set("dataset", "demo")
    from app.main import create_app
    app = create_app(settings)
    ip = local_ip()
    print(f"\n  South Oakleigh Debating & MUN platform ({settings.dataset} data)")
    print(f"  On this laptop:            http://localhost:{args.port}/   (staff: Staff & classes, bottom right)")
    print(f"  Students, on school Wi-Fi: http://{ip}:{args.port}/\n")
    uvicorn.run(app, host=args.host, port=args.port, log_level="warning", ws_ping_interval=20, ws_ping_timeout=20)


if __name__ == "__main__":
    main()
