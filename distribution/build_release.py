"""Package ML Gym from a strict file list. Does not read the user's home or progress."""
import hashlib
import json
from pathlib import Path
import re
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile, ZipInfo

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
CACHE = ROOT / "build" / "win64"
OUTPUT = ROOT / "release"
PY_HASH = "9e35319bffedab8b36ad44d8f377cb4f1733bcec257a0b6d04d94f01486ddb38"
PY_URL = "https://www.python.org/ftp/python/3.13.17/python-3.13.17-embed-amd64.zip"
FILES = [
    "gymapp/__init__.py", "gymapp/desktop.py", "gymapp/mentor.py", "gymapp/planner.py",
    "gymapp/runner.py", "gymapp/server.py", "gymapp/store.py", "gymapp/worker.py",
    "exercises/__init__.py", "exercises/cases.py", "exercises/figures.py",
    "exercises/ml_labs.py", "exercises/numpy_labs.py", "exercises/pandas_labs.py",
    "exercises/retrieval_labs.py", "exercises/sql_labs.py", "exercises/torch_labs.py",
    "static/gym.js", "static/gym.css", "static/gym.js.LEGAL.txt", "ui/index.html",
]
SENSITIVE = re.compile(
    rb"(?i)(?:[a-z]:[\\/]+users[\\/]|/home/[^/]+/|/users/[^/]+/|"
    rb"sk-(?:proj-|or-v1-)?[a-z\d_-]{20,}|gh[pousr]_[a-z\d_]{25,}|"
    rb"-----BEGIN [A-Z ]*PRIVATE KEY|Bearer [A-Za-z\d._-]{15,})"
)


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def crlf(text):
    return text.replace("\r\n", "\n").replace("\n", "\r\n")


def shared(edition):
    files = {f: (ROOT / f).read_bytes() for f in FILES}
    for f in ("launch.py", "FRONTEND-NOTICES.txt"):
        files[f] = (HERE / f).read_bytes()
    # Leave the private local course notes out of the distributed map.
    lines = (ROOT / "docs/skills.md").read_text("utf8").splitlines()
    files["docs/skills.md"] = ("\n".join(s for s in lines if "../../" not in s) + "\n").encode()
    if edition == "mac":
        script = (HERE / "mac.command").read_text("utf8")
        files["START.command"] = script.encode()
        files["START-Codex.command"] = script.replace('launch.py "$@"', 'launch.py --codex "$@"').encode()
    else:
        command = (HERE / (edition + ".cmd")).read_text("ascii")
        files["START.cmd"] = crlf(command).encode("ascii")
        command = command.replace('"launch.py" %*', '"launch.py" --codex %*')
        files["START-Codex.cmd"] = crlf(command).encode("ascii")
    notes = [(HERE / ("README-" + k + ".txt")).read_text("utf8") for k in (edition, "common")]
    files["README.txt"] = crlf("\n\n".join(notes)).encode("utf-8-sig")
    if edition == "lite":
        files["START.command"] = (HERE / "lite.sh").read_text("ascii").encode()
        files["requirements.txt"] = (HERE / "requirements-lite.txt").read_bytes()
    for name, data in files.items():
        if SENSITIVE.search(data):
            raise ValueError(f"Review unexpected credential or personal path in {name}")
    return files


def runtime_files():
    path = CACHE / "cpython.zip"
    if sha(path) != PY_HASH:
        raise ValueError("Embedded Python checksum mismatch")
    with ZipFile(path) as python:
        for name in python.namelist():
            data = python.read(name)
            if name == "python313._pth":
                data = b"python313.zip\r\n.\r\nLib\\site-packages\r\n..\r\nimport site\r\n"
            yield "runtime/" + name, data
    manifest = (HERE / "wheels.json").read_bytes()
    yield "runtime/wheels.json", manifest
    for name, checksum in json.loads(manifest).items():
        wheel = CACHE / "wheels" / name
        if sha(wheel) != checksum:
            raise ValueError(f"Wheel checksum mismatch: {name}")
        with ZipFile(wheel) as package:
            paths = package.namelist()
            if not any("license" in f.lower() for f in paths):
                raise ValueError("Review notices " + name)
            for f in paths:
                if "\\" in f or ":" in f or f.startswith("/") or ".." in f.split("/"):
                    raise ValueError(f"Unsafe package member: {name}/{f}")
        yield "runtime/wheels/" + name, wheel.read_bytes()


def build(edition, label):
    OUTPUT.mkdir(exist_ok=True)
    dest = OUTPUT / ("ML-Gym-" + label + ".zip")
    pending = dest.with_suffix(".part")
    expected = set()

    def put(name, data):
        entry = ZipInfo("ML-Gym/" + name, (2026, 12, 14, 0, 0, 0))
        entry.create_system = 3
        entry.external_attr = (0o100755 if name.endswith((".command", ".exe")) else 0o100644) << 16
        entry.compress_type = ZIP_STORED if name.endswith((".whl",".zip")) else ZIP_DEFLATED
        out.writestr(entry, data)
        expected.add(entry.filename)

    with ZipFile(pending, "w") as out:
        for name, data in shared(edition).items():
            put(name, data)
        if edition == "portable":
            for name, data in runtime_files():
                put(name, data)
    with ZipFile(pending) as z:
        if set(z.namelist()) != expected or len(expected) != len(z.namelist()) or z.testzip():
            raise ValueError("Archive integrity error")
        for name in z.namelist():
            if re.search(r"(?i)(?:\.sqlite|\.db$|/data/|\.env|\.codex|__pycache__|node_modules|test-artifacts|\.git/)",name):
                raise ValueError(name)
    pending.replace(dest)
    print(dest.name, len(expected), dest.stat().st_size, sha(dest))
    return dest


if __name__ == "__main__":
    lite = build("lite", "Lite")
    portable = build("portable", "Windows-x64")
    (OUTPUT / "SHA256SUMS.txt").write_text(
        "".join(f"{sha(p)}  {p.name}\n" for p in (portable, lite)), encoding="ascii"
    )
