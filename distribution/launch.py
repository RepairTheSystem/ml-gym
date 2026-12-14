"""Entry point for the shared builds. Only standard library imports before setup."""
import argparse
import ctypes
import hashlib
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import threading
import time
from urllib.request import Request, build_opener, ProxyHandler
import webbrowser
import zipfile


ROOT = Path(__file__).resolve().parent
RUNTIME = ROOT / "runtime"
PACKAGES = RUNTIME / "Lib" / "site-packages"
FLAG = ".mlgym-ready"
ENV = ROOT / ".venv"
PORT = 8775


def digest(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def portable():
    manifest = RUNTIME / "wheels.json"
    target = PACKAGES / FLAG
    build_id = digest(manifest)
    if target.is_file() and target.read_text("ascii") == build_id:
        return
    if PACKAGES.exists():
        raise RuntimeError("Please unpack this version into a new empty folder.")
    wheels = json.loads(manifest.read_text("ascii"))
    print("First start: preparing libraries offline. Keep this window open.", flush=True)
    PACKAGES.parent.mkdir(exist_ok=True)
    # Atomic first installation. If interrupted, a subsequent start can retry.
    with tempfile.TemporaryDirectory(dir=PACKAGES.parent, prefix="prep-") as work:
        stage = Path(work) / "libs"
        for i, (name, checksum) in enumerate(wheels.items(), start=1):
            path = RUNTIME / "wheels" / name
            if path.name != name or not name.endswith(".whl") or digest(path) != checksum:
                raise RuntimeError("Damaged package. Extract the original ZIP again: " + name)
            print(f"[{i}/{len(wheels)}] {name.split('-')[0]}", flush=True)
            with zipfile.ZipFile(path) as archive:
                archive.extractall(stage)
        (stage / FLAG).write_text(build_id, encoding="ascii")
        stage.rename(PACKAGES)


def lite():
    """Use a private virtual environment. No system Python packages are modified."""
    import venv

    python = ENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    lock = ROOT / "requirements.txt"
    marker = ENV / FLAG
    # Reuse the interpreter that owns the wheels even if py or PATH now
    # resolves to a different minor release. Rebuilding in place can mix ABIs.
    wanted = digest(lock)
    if marker.is_file():
        if not python.is_file() or marker.read_text("ascii") != wanted:
            raise RuntimeError("Please unpack this version into a new empty folder.")
    else:
        print("First start: downloading libraries into .venv. Keep this window open.", flush=True)
        if not python.is_file():
            venv.create(ENV, with_pip=True)
        else:
            subprocess.run([str(python), "-I", "-m", "ensurepip"], check=True)
        install = [str(python), "-I", "-m", "pip", "--isolated", "install",
                   "--disable-pip-version-check", "--only-binary=:all:"]
        if sys.platform.startswith("linux"):
            # Choose the CPU wheel to avoid installing a CUDA stack.
            subprocess.run([*install, "--index-url", "https://download.pytorch.org/whl/cpu",
                            "--extra-index-url", "https://pypi.org/simple", "torch==2.11.0+cpu"], check=True)
        subprocess.run([*install, "--index-url", "https://pypi.org/simple", "-r", str(lock)], check=True)
        marker.write_text(wanted, encoding="ascii")
    return subprocess.call([str(python), "-I", "-B", "-X", "utf8", str(ROOT / "launch.py"),
                            *sys.argv[1:], "--inside-venv"])


def profile_dir():
    if os.name == "nt":
        base = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support"
    else:
        base = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share"))
    return base / "MLGym"


def open_tab(url):
    for _ in range(60):
        try:
            with socket.create_connection(("127.0.0.1", PORT), timeout=0.3):
                break
        except OSError:
            time.sleep(0.15)
    else:
        return
    webbrowser.open(url)


def main():
    args = argparse.ArgumentParser(description="ML Gym")
    args.add_argument("--codex", action="store_true", help="Enable your own Codex account")
    args.add_argument("--no-browser", action="store_true")
    args.add_argument("--prepare-only", action="store_true")
    args.add_argument("--inside-venv", action="store_true", help=argparse.SUPPRESS)
    opts = args.parse_args()
    if not (3, 11) <= sys.version_info[:2] <= (3, 13):
        raise RuntimeError("Use Python 3.11, 3.12 or 3.13 (64-bit).")
    if RUNTIME.is_dir() and sys.platform == "darwin":
        if (Path(sys.executable).resolve() != (RUNTIME / "bin/python3").resolve()
                or Path(sys.prefix).resolve() != RUNTIME):
            raise RuntimeError("Use START.command in the unpacked ML-Gym folder.")
    elif RUNTIME.is_dir():
        if Path(sys.executable).resolve() != RUNTIME / "python.exe":
            raise RuntimeError("Use START.cmd in the unpacked ML-Gym folder.")
        portable()
    elif not opts.inside_venv:
        return lite()
    elif Path(sys.prefix).resolve() != ENV.resolve():
        raise RuntimeError("Run launch.py without --inside-venv.")
    if opts.prepare_only:
        print("ML Gym is ready.")
        return 0
    if os.name == "nt":
        try:
            ctypes.WinDLL("msvcp140.dll")
        except OSError:
            print("For PyTorch install Microsoft Visual C++ x64: https://aka.ms/vc14/vc_redist.x64.exe")
    sys.path.insert(0, str(ROOT))
    os.environ["ML_GYM_OFFLINE"] = "0" if opts.codex else "1"
    import uvicorn
    from gymapp.server import create_app
    from gymapp.mentor import available
    from gymapp.desktop import locate_codex

    if opts.codex:
        locate_codex()
        if not available():
            print("Codex CLI not found. Local hints are still available.")
    url = f"http://127.0.0.1:{PORT}/"
    database = profile_dir() / "gym.sqlite3"
    print("ML Gym |", "Codex" if available() else "Offline", "|", url)
    print("Progress:", database, flush=True)
    opener = build_opener(ProxyHandler({}))
    try:
        with opener.open(Request(url + "api/state", headers={"X-ML-Gym": "1"}), timeout=0.6) as r:
            existing = json.load(r)
        if isinstance(existing, dict) and "task_count" in existing:
            if existing.get("available") != available():
                raise RuntimeError("Close the previous ML Gym window with Ctrl+C before switching modes.")
            if not opts.no_browser:
                webbrowser.open(url)
            return 0
    except (OSError, ValueError):
        pass
    app = create_app(database)
    if sys.platform == "darwin":
        from gymapp.runner import prepare_fonts
        threading.Thread(target=prepare_fonts, daemon=True).start()
    if not opts.no_browser:
        threading.Thread(target=open_tab, args=(url,), daemon=True).start()
    print("Keep this window open. Press Ctrl+C to stop ML Gym.", flush=True)
    uvicorn.run(app, host="127.0.0.1", port=PORT, access_log=False)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit(0)
    except (RuntimeError, OSError, subprocess.CalledProcessError, zipfile.BadZipFile) as exc:
        print("ML Gym:", exc, file=sys.stderr)
        sys.exit(1)
