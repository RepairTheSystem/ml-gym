"""Запуск у себя на компьютере. python start.py --help"""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import threading
from urllib.request import urlopen
import webbrowser

import uvicorn

from gymapp.desktop import locate_codex

ROOT = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description="ML Gym • Python, LLM и NLP")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument(
        "--no-browser", action="store_true", help="Не открывать вкладку автоматически"
    )
    parser.add_argument("--offline", action="store_true", help="Не обращаться к Codex")
    args = parser.parse_args()
    if args.offline:
        os.environ["ML_GYM_OFFLINE"] = "1"
    url = f"http://127.0.0.1:{args.port}/"
    if not args.no_browser:
        try:
            with urlopen(url, timeout=1) as response:
                if b"<title>ML Gym" in response.read(2048):
                    webbrowser.open(url)
                    return
        except OSError:
            pass
    locate_codex()
    if not all((ROOT / "static" / f"gym.{ext}").is_file() for ext in ("js", "css")):
        pnpm = shutil.which("pnpm")
        if not pnpm:
            raise SystemExit("Для первой сборки установи pnpm или скопируй готовую папку static.")
        subprocess.run([pnpm, "install", "--frozen-lockfile"], cwd=ROOT, check=True)
        subprocess.run([pnpm, "run", "build"], cwd=ROOT, check=True)
    from gymapp.server import codespace_host, create_app

    app = create_app(forwarded_host=codespace_host(args.port))
    print("ML Gym", url, flush=True)
    if not args.no_browser:
        threading.Timer(1.2, webbrowser.open, args=(url,)).start()
    uvicorn.run(app, host="127.0.0.1", port=args.port, access_log=False)


if __name__ == "__main__":
    main()
