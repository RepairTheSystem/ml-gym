"""Locate Codex when ML Gym is opened from Windows Explorer."""
import os
from pathlib import Path
import shutil
import subprocess


def locate_codex():
    """When launched from Explorer the packaged CLI often isn't on PATH."""
    if os.name != "nt" or shutil.which("codex") or os.getenv("ML_GYM_OFFLINE") == "1":
        return
    try:
        result = subprocess.run(
            [
                "powershell.exe",
                "-NoProfile",
                "-NonInteractive",
                "-Command",
                "(Get-AppxPackage -Name OpenAI.Codex | Select-Object -First 1).InstallLocation",
            ],
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
            timeout=10,
            creationflags=subprocess.CREATE_NO_WINDOW,
            check=True,
        )
        if result.stdout.strip():
            folder = Path(result.stdout.strip()) / "app" / "resources"
            if folder.is_absolute() and (folder / "codex.exe").is_file():
                os.environ["PATH"] = str(folder) + os.pathsep + os.environ.get("PATH", "")
    except (OSError, subprocess.SubprocessError, UnicodeError):
        pass
