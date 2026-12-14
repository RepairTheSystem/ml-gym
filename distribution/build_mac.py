"""Create a native, self-contained macOS ZIP in a fresh build directory."""
import argparse
import os
from pathlib import Path
import platform
import subprocess
import sys
import tarfile
import tempfile
from zipfile import ZipFile

from build_release import HERE, OUTPUT, sha, shared

RELEASE = "20261211"
PYTHON = "3.12.16"
BUILDS = {
    "arm64": ("aarch64", "Apple-Silicon", "2.2.6", "2.11.0",
              "3bd0bed8be496ce15ab7cd4e6d0426a43d72c238c3e101a618f078b8204ce937"),
    "x86_64": ("x86_64", "Intel", "1.26.4", "2.2.2",
               "d09ad35535460dab4e0138ff7773c6d28694efa012898b5ae82d278e9d6f157d"),
}


def run(*args):
    subprocess.run(args, check=True)


def build(arch):
    if sys.platform != "darwin" or platform.machine() != arch or sys.version_info < (3, 12):
        raise RuntimeError("Build natively on the target Mac with Python 3.12+")
    target, label, numpy, torch, checksum = BUILDS[arch]
    name = f"cpython-{PYTHON}%2B{RELEASE}-{target}-apple-darwin-install_only_stripped.tar.gz"
    url = f"https://github.com/astral-sh/python-build-standalone/releases/download/{RELEASE}/{name}"
    OUTPUT.mkdir(exist_ok=True)
    dest = OUTPUT / f"ML-Gym-macOS-{label}.zip"
    with tempfile.TemporaryDirectory(prefix="mlgym-") as temp:
        folder = Path(temp).resolve()
        archive = folder / "python.tar.gz"
        run("/usr/bin/curl", "-fsSL", "--retry", "3", "--proto", "=https", url, "-o", archive)
        if sha(archive) != checksum:
            raise ValueError("Python archive checksum mismatch")
        with tarfile.open(archive) as tar:
            tar.extractall(folder, filter="data")
        app = folder / "ML-Gym"
        app.mkdir()
        runtime = app / "runtime"
        (folder / "python").rename(runtime)
        py = [runtime / "bin/python3", "-I", "-B", "-X", "utf8"]
        run(*py, "-c", f"import platform; assert platform.python_version() == '{PYTHON}' and platform.machine() == '{arch}'")
        requirements = (HERE / "requirements-lite.txt").read_text("ascii").splitlines()
        pins = [s for s in requirements if not s.startswith(("torch==", "numpy=="))]
        pins.extend([f"numpy=={numpy}", f"torch=={torch}"])
        pip = [*py, "-m", "pip", "--isolated", "--disable-pip-version-check"]
        run(*pip, "install", "--no-cache-dir", "--no-compile", "--only-binary=:all:",
            "--index-url", "https://pypi.org/simple", *pins)
        run(*pip, "check")
        libraries = subprocess.check_output([*pip, "list", "--format=freeze"], text=True)
        print(libraries)
        (app / "COMPONENTS.txt").write_text(
            f"CPython {PYTHON} ({arch})\n{url}\nSHA256 {checksum}\n\nPyPI\n{libraries}", "utf8"
        )

        # Console wrappers created by pip point to the temporary build path.
        # The runner and launcher only invoke the interpreter itself.
        for entry in (runtime / "bin").iterdir():
            if entry.is_file() and not entry.is_symlink():
                with entry.open("rb") as script:
                    wrapper = script.read(2) == b"#!"
                if wrapper:
                    entry.unlink()
        for entry in runtime.rglob("*"):
            if entry.is_symlink():
                if not entry.exists():
                    entry.unlink()
                elif os.path.isabs(os.readlink(entry)) or not entry.resolve().is_relative_to(runtime):
                    raise ValueError(f"Non-portable symlink: {entry.relative_to(runtime)}")
        if not (runtime / "bin/python3").is_file():
            raise RuntimeError("No python3 interpreter left in bundle")
        files = shared("mac")
        readme = files["README.txt"].decode("utf-8-sig")
        files["README.txt"] = (readme.replace("@ARCH@", label).replace("@NUMPY@", numpy)
                               .replace("@TORCH@", torch).replace("\r\n", "\n").encode("utf8"))
        for path, content in files.items():
            out = app / path
            out.parent.mkdir(exist_ok=True, parents=True)
            out.write_bytes(content)
            if path.endswith(".command"):
                out.chmod(0o755)
        if dest.exists():
            raise FileExistsError(f"Use a new release folder: {dest}")
        run("/usr/bin/ditto", "-c", "-k", "--norsrc", "--noextattr", "--keepParent", app, dest)

    with ZipFile(dest) as z:
        names = z.namelist()
        if len(names) != len(set(names)) or z.testzip():
            raise ValueError("Damaged or ambiguous ZIP")
        for name in names:
            if (not name.startswith("ML-Gym/") or ".." in Path(name).parts or
                    name.startswith(("ML-Gym/data/", "ML-Gym/.git/", "ML-Gym/.codex/"))):
                raise ValueError(name)
        for cmd in ("START.command", "START-Codex.command"):
            if not (z.getinfo("ML-Gym/" + cmd).external_attr >> 16) & 0o111:
                raise ValueError(f"Launch script is not executable: {cmd}")
    print(dest.name, dest.stat().st_size, sha(dest))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("arch", choices=BUILDS)
    build(parser.parse_args().arch)
