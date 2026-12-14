"""Developer check: python distribution/check_bundle.py <unpacked ML-Gym> [--full]."""

import argparse
import base64
from concurrent.futures import ThreadPoolExecutor
import importlib
import io
import os
from pathlib import Path
import site
import subprocess
import sys
import tempfile


SMOKE = (
    "np-item-scores",
    "pd-category-revenue",
    "torch-energy",
    "plt-latency",
    "sns-length",
    "sql-token-volume",
    "case-rag",
)


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def launch(root, full):
    """Re-exec this script outside the developer environment and outside the product tree."""
    python = root / "runtime" / "python.exe"
    require(python.is_file(), f"Missing bundled interpreter: {python}")
    windows = Path(os.environ["SystemRoot"])
    command = [
        str(python), "-I", "-B", "-X", "utf8", str(Path(__file__).resolve()),
        str(root), "--inside-bundle",
    ]
    if full:
        command.append("--full")
    with tempfile.TemporaryDirectory(prefix="mlgym-bundle-") as temp:
        env = {
            "SYSTEMROOT": str(windows),
            "WINDIR": str(windows),
            "PATH": os.pathsep.join(map(str, [windows / "System32", windows])),
            "ML_GYM_OFFLINE": "1",
            "ML_GYM_DB": ":memory:",
            "MPLBACKEND": "Agg",
            "OMP_NUM_THREADS": "1",
            "OPENBLAS_NUM_THREADS": "1",
        }
        for name in ("TEMP", "TMP", "HOME", "USERPROFILE", "APPDATA", "LOCALAPPDATA", "MPLCONFIGDIR"):
            env[name] = temp
        return subprocess.run(command, cwd=temp, env=env, check=False).returncode


def verify_runtime(root):
    runtime = root / "runtime"
    require(Path(sys.executable).resolve() == runtime / "python.exe", "Wrong interpreter")
    require(sys.version_info[:2] == (3, 13), f"Expected CPython 3.13, got {sys.version}")
    require(sys.flags.isolated and sys.flags.utf8_mode and sys.dont_write_bytecode,
            "Expected -I -B -X utf8")
    require(not site.ENABLE_USER_SITE, "User site must be disabled")
    for path in sys.path:
        require(Path(path).resolve().is_relative_to(root), f"Foreign import path: {path}")
    for filename in ("runtime/python313._pth", "ui/index.html", "static/gym.js",
                     "static/gym.css", "docs/skills.md", "gymapp/worker.py"):
        require((root / filename).is_file(), f"Missing bundle file: {filename}")

    # Import dependencies here as well as in the runner. A missing native DLL then
    # gets a useful traceback instead of the generic worker error.
    print("Runtime:", sys.executable, sys.version.split()[0], flush=True)
    for name in ("gymapp", "exercises", "gymapp.server", "uvicorn", "fastapi", "pydantic",
                 "numpy", "pandas", "torch", "matplotlib", "seaborn", "sqlite3"):
        module = importlib.import_module(name)
        require(Path(module.__file__).resolve().is_relative_to(root),
                f"Foreign module: {name} from {module.__file__}")
        print("Import OK:", name, getattr(module, "__version__", ""), flush=True)
    import sqlite3
    from contextlib import closing

    with closing(sqlite3.connect(":memory:")) as db:
        result = db.execute("SELECT json_extract('[42]', '$[0]')").fetchone()
        require(result == (42,), "SQLite JSON support is required")


def verify_task(task):
    from gymapp.runner import run_code

    result = run_code(task, task["solution"], check=True)
    count = len(task["cases"])
    require(count > 0 and result["status"] == "passed" and result["passed"] == result["total"] == count,
            f"{task['id']}: {result['status']} {result['passed']}/{count} {result['message']}")
    outputs = result["outputs"]
    if task.get("plot"):
        from PIL import Image

        image = next((out for out in outputs if out["kind"] == "image"), None)
        require(image, f"{task['id']}: missing image")
        data = base64.b64decode(image["data"], validate=True)
        with Image.open(io.BytesIO(data)) as png:
            require(png.format == "PNG" and min(png.size) > 0, f"{task['id']}: invalid PNG")
            png.verify()
    elif task["skill"].startswith(("pd.", "sql.")) or task["id"] == "case-judge":
        table = next((out for out in outputs if out["kind"] == "table"), None)
        require(table and isinstance(table["columns"], list) and table["columns"]
                and isinstance(table["rows"], list)
                and all(len(row) == len(table["columns"]) for row in table["rows"]),
                f"{task['id']}: invalid table")
    return result["passed"]


def verify_catalog(full):
    from gymapp.planner import TASKS, roadmap

    require(len(TASKS) == 96, f"Expected 96 tasks, found {len(TASKS)}")
    require({t["skill"] for t in TASKS.values()} <= {s["skill"] for s in roadmap()},
            "Missing skills in docs/skills.md")
    tasks = list(TASKS.values()) if full else [TASKS[key] for key in SMOKE]
    expected = sum(len(t["cases"]) for t in tasks)
    passed = 0
    with ThreadPoolExecutor(max_workers=2) as pool:
        for index, (task, count) in enumerate(zip(tasks, pool.map(verify_task, tasks)), 1):
            passed += count
            print(f"{index}/{len(tasks)}  {task['id']}  OK ({count})", flush=True)
    require(passed == expected, f"Expected {expected} inputs, got {passed}")
    print(f"PASS: {len(tasks)} tasks, {passed}/{expected} inputs", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--full", action="store_true", help="Check all 96 exercises")
    parser.add_argument("--inside-bundle", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    root = args.root.resolve(strict=True)
    if not args.inside_bundle:
        return launch(root, args.full)
    verify_runtime(root)
    verify_catalog(args.full)
    return 0


if __name__ == "__main__":
    sys.exit(main())
