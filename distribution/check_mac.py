"""Check an unpacked macOS release: python3 distribution/check_mac.py <ML-Gym> [--full]."""
import argparse
from http.client import HTTPConnection
import importlib
import json
import os
from pathlib import Path
import platform
import signal
import site
import socket
import subprocess
import sys
import tempfile
import time


# The bundled interpreter runs this file with -I. Import just the test helpers
# from the checkout, then leave only the release on the application import path.
sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_bundle import require, verify_catalog
sys.path.pop(0)

HOST = "127.0.0.1"
PORT = 8775


def launch(root, full):
    require(sys.platform == "darwin", "Run on a Mac of the same architecture as the ZIP")
    start = root / "START.command"
    python = root / "runtime/bin/python3"
    for path in (start, python):
        require(path.is_file() and os.access(path, os.X_OK), f"Not executable: {path}")
        require(path.resolve().is_relative_to(root), f"File outside the release: {path}")
    with tempfile.TemporaryDirectory(prefix="ml-gym-mac-") as temp:
        env = dict(HOME=temp, TMPDIR=temp, MPLCONFIGDIR=temp, MPLBACKEND="Agg",
                   PATH="/usr/bin:/bin:/usr/sbin:/sbin", LANG="en_US.UTF-8",
                   OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1", ML_GYM_OFFLINE="1")
        subprocess.run([start, "--prepare-only"], cwd=temp, env=env, check=True, timeout=90)
        args = [python, "-I", "-B", "-X", "utf8", Path(__file__).resolve(),
                root, "--inside-bundle", platform.machine()]
        if full:
            args.append("--full")
        return subprocess.run(args, cwd=temp, env=env).returncode


def verify_runtime(root, arch):
    runtime = root / "runtime"
    require(sys.platform == "darwin" and platform.machine() == arch, "Wrong CPU architecture")
    require(Path(sys.executable).resolve() == (runtime / "bin/python3").resolve(), "Wrong Python")
    require(sys.version_info[:2] == (3, 12), f"Expected CPython 3.12, got {sys.version}")
    require(sys.flags.isolated and not site.ENABLE_USER_SITE, "Expected an isolated interpreter")
    for path in sys.path:
        require(Path(path).resolve().is_relative_to(runtime), f"Foreign import path: {path}")
    print("Runtime:", sys.executable, sys.version.split()[0], arch, flush=True)
    sys.path.insert(0, str(root))
    from gymapp.runner import prepare_fonts
    fonts = prepare_fonts()
    require(fonts, "Expected a usable Matplotlib font index")
    for name, data in fonts.items():
        Path(os.environ["MPLCONFIGDIR"], name).write_bytes(data)
    for name in ("gymapp", "exercises", "gymapp.server", "uvicorn", "fastapi", "pydantic",
                 "numpy", "pandas", "torch", "matplotlib", "seaborn", "sqlite3"):
        module = importlib.import_module(name)
        base = root if name.startswith(("gymapp", "exercises")) else runtime
        require(Path(module.__file__).resolve().is_relative_to(base), f"Foreign module: {name}")
        print("Import OK:", name, getattr(module, "__version__", ""), flush=True)


def request(path, payload=None):
    conn = HTTPConnection(HOST, PORT, timeout=35)
    try:
        body = json.dumps(payload) if payload is not None else None
        conn.request("GET" if body is None else "POST", path, body, {
            "X-ML-Gym": "1", "Content-Type": "application/json", "Origin": f"http://{HOST}:{PORT}",
        })
        response = conn.getresponse()
        data = response.read()
        require(response.status == 200, f"{path}: {response.status} {data[:200]!r}")
        return json.loads(data) if path.startswith("/api/") else data
    finally:
        conn.close()


def verify_launcher(root):
    # Never send an exercise to an existing ML Gym instance.
    with socket.socket() as probe:
        probe.bind((HOST, PORT))
    process = subprocess.Popen([root / "START.command", "--no-browser"], start_new_session=True)
    try:
        deadline = time.monotonic() + 60
        while True:
            require(process.poll() is None, f"Launcher exited early: {process.returncode}")
            try:
                state = request("/api/state")
                break
            except ConnectionRefusedError:
                require(time.monotonic() < deadline, "Timed out waiting for the server")
                time.sleep(0.2)
        db = Path.home() / "Library/Application Support/MLGym/gym.sqlite3"
        require(db.is_file() and not state["available"] and state["session"] is None
                and state["stats"]["total"] == 0, "Expected an empty offline profile")
        require(b"ML Gym" in request("/") and request("/static/gym.js") and request("/static/gym.css"),
                "Missing frontend")
        task = request("/api/do", {"action": "start", "minutes": 35})["current"]
        require(task["task_id"] == "np-item-scores", "Unexpected first task")
        checked = request("/api/do", {
            "action": "check", "attempt": task["id"],
            "code": "def solve(scores):\n    return scores.mean(axis=0)",
        })
        require(checked["current"]["result"]["status"] == "passed" and checked["stats"]["solo"] == 1,
                f"NumPy exercise failed: {checked['current']['result']['message']}")
        print("PASS: START.command, offline profile, frontend and NumPy via HTTP", flush=True)
    finally:
        if process.poll() is None:
            os.killpg(process.pid, signal.SIGTERM)
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                os.killpg(process.pid, signal.SIGKILL)
                process.wait()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--full", action="store_true", help="Check all 96 exercises")
    parser.add_argument("--inside-bundle", choices=("arm64", "x86_64"), help=argparse.SUPPRESS)
    args = parser.parse_args()
    root = args.root.resolve(strict=True)
    if not args.inside_bundle:
        return launch(root, args.full)
    verify_runtime(root, args.inside_bundle)
    verify_launcher(root)
    if args.full:
        from gymapp.planner import TASKS
        require(sum(len(t["cases"]) for t in TASKS.values()) == 350, "Expected 350 inputs")
    verify_catalog(args.full)
    return 0


if __name__ == "__main__":
    sys.exit(main())
