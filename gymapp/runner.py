"""Run trusted personal exercises locally. A child process is not a security sandbox."""

import json
import os
from pathlib import Path
import site
import subprocess
import sys
import tempfile


TIMEOUT_SECONDS = 25
MAX_RESULT_BYTES = 5_000_000
WORKER = Path(__file__).with_name("worker.py").resolve()


def _environment(folder: str) -> dict:
    # Keep library / Windows loader paths. Never pass API credentials to the worker.
    env = {k: os.environ[k] for k in ("SYSTEMROOT", "WINDIR", "PATH") if k in os.environ}
    env.update({k: folder for k in ("TEMP", "TMP", "TMPDIR", "HOME", "USERPROFILE")})
    env.update(MPLBACKEND="Agg", MPLCONFIGDIR=folder, OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1")
    return env


def run_code(task: dict, code: str, check: bool) -> dict:
    """Show the public example, optionally run the suite, and return JSON-safe output."""
    total = len(task["cases"]) if check else 0

    def failure(message: str, kind: str = "infra") -> dict:
        return dict(
            status="infra",
            passed=0,
            total=total,
            stdout="",
            outputs=[],
            message=message,
            error_kind=kind,
        )

    # Preview gets no reference code or private cases, even in the request.
    request = dict(
        code=code,
        check=check,
        setup=task["setup"],
        signature=task["signature"],
        cases=task["cases"] if check else task["cases"][:1],
        plot=bool(task.get("plot")),
        user_site=site.getusersitepackages() if site.ENABLE_USER_SITE else None,
    )
    if check:
        request["solution"] = task["solution"]
    try:
        with tempfile.TemporaryDirectory(prefix="mlgym-") as folder:
            result = Path(folder, "result.json")
            completed = subprocess.run(
                [sys.executable, "-I", "-B", "-X", "utf8", str(WORKER)],
                cwd=folder,
                env=_environment(folder),
                input=json.dumps(request, ensure_ascii=False).encode(),
                timeout=TIMEOUT_SECONDS,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            if (
                completed.returncode
                or not result.is_file()
                or result.stat().st_size > MAX_RESULT_BYTES
            ):
                return failure(
                    "Процесс Python завершился без допустимого результата. Проверь размер вывода."
                )
            data = json.loads(result.read_bytes())
            if not isinstance(data, dict) or data.get("status") not in {
                "ran",
                "passed",
                "failed",
                "error",
                "infra",
            }:
                return failure("Не удалось прочитать ответ процесса Python.")
            return data
    except subprocess.TimeoutExpired:
        return failure(
            f"Превышен лимит {TIMEOUT_SECONDS} с. Проверь циклы и повтори запуск.", "timeout"
        )
    except (OSError, ValueError):
        return failure("Не удалось запустить Python или прочитать результат. Проверь окружение.")
