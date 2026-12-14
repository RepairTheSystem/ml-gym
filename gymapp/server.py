"""Однопользовательское веб-приложение. Запускать только на loopback."""
import json
import os
from pathlib import Path
import re
from threading import Lock
import time
from typing import Literal

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from starlette.middleware.trustedhost import TrustedHostMiddleware

from . import mentor, store
from .planner import candidates, memory, roadmap, TASKS
from .runner import run_code

ROOT = Path(__file__).resolve().parents[1]


class Command(BaseModel):
    action: Literal[
        "start",
        "save",
        "run",
        "check",
        "hint",
        "show",
        "review",
        "followup",
        "skip",
        "next",
        "finish",
        "ai",
    ]
    attempt: int = 0
    code: str | None = Field(None, max_length=40000)
    question: str = Field("", max_length=1000)
    mode: Literal["practice", "case", "interview"] = "practice"
    track: Literal["", "np", "pd", "torch", "plt", "sns", "sql", "ml", "rec"] = ""
    minutes: Literal[30, 35, 40] = 35
    ai: bool = False


def require(condition, message="Состояние изменилось. Обнови страницу."):
    if not condition:
        raise HTTPException(409, message)


def assign(db, session):
    now = int(time.time())
    hist = store.history(db)
    choices, remaining = candidates(session, hist, now)
    if not choices:
        store.close_session(db, session, now)
        return
    task = choices[0]
    source, reason = "local", task["reason"]
    # Время интервью не тратим на ожидание модели.
    if session["ai"] and len(choices) > 1 and session["mode"] != "interview":
        answer = mentor.ask(
            "choose",
            {"remaining": remaining, "candidates": choices, "memory": memory(hist, now)[-8:]},
        )
        chosen = next((c for c in choices if c["id"] == answer["task_id"]), None)
        if chosen and answer["source"] == "codex":
            task, source, reason = chosen, "codex", answer["text"]
        else:
            reason = answer["text"] + " " + reason
    db.execute(
        """INSERT INTO attempts(session_id,task_id,started,code,source,reason,novel)
        VALUES (?,?,?,?,?,?,?)""",
        (
            session["id"],
            task["id"],
            int(time.time()),
            store.starter(TASKS[task["id"]]),
            source,
            reason,
            int(task["new"]),
        ),
    )


def respond(db, session, a, cmd):
    action = cmd.action
    require(
        session["ended"] or session["mode"] != "interview",
        "Разбор откроется после завершения собеседования.",
    )
    task = TASKS[a["task_id"]]
    level = a["hints"] + 1
    if action == "hint":
        require(
            a["outcome"] == "open" and level <= len(task["hints"]), "Все подсказки уже открыты."
        )
    result = json.loads(a["result"])
    payload = dict(
        title=task["title"],
        prompt=("Решение на SQL, диалект SQLite. " if "sql" in task else "") + task["prompt"],
        code=a["code"],
        result=result,
        question=cmd.question.strip(),
        level=level,
        memory=memory(store.history(db), int(time.time()))[-8:],
    )
    if action == "hint":
        payload["hint"] = task["hints"][level - 1]
    if action == "followup":
        payload["dialog"] = store.rows(
            db,
            """SELECT question,text FROM messages
            WHERE attempt_id=? AND source!='offline' ORDER BY id DESC LIMIT 4""",
            a["id"],
        )[::-1]
    allow_model = session["ai"] if not session["ended"] else cmd.ai
    answer = mentor.ask(action, payload) if allow_model else {"source": "offline", "text": ""}
    source, text = answer["source"], answer["text"]
    helped = source == "codex"
    if not helped:
        if action == "hint":
            text = (text + " " + payload["hint"]).strip()
            source = "local"
        elif not text:
            text = "Разбор с GPT доступен при включённом Codex."
    if action == "hint":
        db.execute("UPDATE attempts SET hints=? WHERE id=?", (level, a["id"]))
    db.execute(
        "INSERT INTO messages(attempt_id,kind,source,question,text) VALUES (?,?,?,?,?)",
        (a["id"], action, source, cmd.question, text),
    )


def execute(db, cmd, now):
    session = store.active(db)
    action = cmd.action
    if action == "start":
        require(not session, "Уже есть открытая тренировка.")
        track = cmd.track if cmd.mode == "practice" else ""
        duration = 35 if cmd.mode == "case" else cmd.minutes
        deadline = now + duration * 60 if cmd.mode == "interview" else None
        db.execute(
            """INSERT INTO sessions(mode,track,minutes,started,deadline,ai) VALUES(?,?,?,?,?,?)""",
            (cmd.mode, track, duration, now, deadline, int(cmd.ai)),
        )
        assign(db, store.active(db))
        return
    if action in ("review", "followup"):
        require(
            not session or session["mode"] != "interview",
            "Разбор откроется после завершения собеседования.",
        )
        previous = store.one(db, "SELECT * FROM attempts WHERE id=?", cmd.attempt)
        require(previous)
        owner = store.one(db, "SELECT * FROM sessions WHERE id=?", previous["session_id"])
        if owner["ended"]:
            respond(db, owner, previous, cmd)
            return
    require(session, "Занятие завершено. Обнови страницу для просмотра результатов.")
    a = store.latest(db, session["id"])
    require(a and a["id"] == cmd.attempt)
    opened = a["outcome"] == "open"
    if opened and cmd.code is not None and cmd.code != a["code"]:
        a["code"] = cmd.code
        a["result"] = "{}"
        db.execute("UPDATE attempts SET code=?,result='{}' WHERE id=?", (a["code"], a["id"]))
    if action == "save":
        return
    if action == "ai":
        db.execute("UPDATE sessions SET ai=? WHERE id=?", (int(cmd.ai), session["id"]))
        return
    if action == "finish":
        store.close_session(db, session, now)
        return
    if action == "next":
        require(not opened, "Сначала заверши задачу или пропусти её.")
        assign(db, session)
        return
    if action in ("hint", "review", "followup"):
        respond(db, session, a, cmd)
        return
    require(opened, "Задача уже завершена.")
    if action in ("skip", "show"):
        require(
            action != "show" or session["mode"] != "interview",
            "Эталон откроется после завершения собеседования.",
        )
        outcome = "shown" if action == "show" else "skipped"
        db.execute("UPDATE attempts SET outcome=?,finished=? WHERE id=?", (outcome, now, a["id"]))
        return

    check = action == "check"
    task = TASKS[a["task_id"]]
    code = a["code"]
    if "sql" in task:
        code = f"def solve(db):\n    return pd.read_sql_query({code!r}, db)"
    result = run_code(task, code, check)
    finished = int(time.time())
    outcome = "open"
    if check and result["status"] == "passed":
        reviewed = store.one(
            db, "SELECT id FROM messages WHERE attempt_id=? AND source='codex'", a["id"]
        )
        outcome = "assisted" if a["hints"] or reviewed else "solo"
    error = result.get("error_kind", "") if result["status"] in ("error", "failed") else ""
    db.execute(
        """UPDATE attempts SET result=?,checks=checks+?,outcome=?,finished=?,error_kind=?
        WHERE id=?""",
        (
            json.dumps(result, ensure_ascii=False),
            int(check),
            outcome,
            finished if outcome != "open" else None,
            error or a["error_kind"],
            a["id"],
        ),
    )


def codespace_host(port):
    """Derive this one forwarded hostname from the container, never request headers."""
    if os.getenv("CODESPACES") != "true":
        return None
    name = os.environ.get("CODESPACE_NAME", "")
    domain = os.environ.get("GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN", "app.github.dev")
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name) or not re.fullmatch(
        r"[a-z0-9-]+(?:\.[a-z0-9-]+)+", domain
    ):
        raise ValueError("Invalid Codespaces forwarding information")
    return f"{name}-{port}.{domain}"


def create_app(path=None, *, forwarded_host=None):
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    hosts = ["127.0.0.1", "localhost"]
    if forwarded_host:
        hosts.append(forwarded_host)
    db_path = path or os.getenv("ML_GYM_DB") or ROOT / "data" / "gym.sqlite3"
    store.init(db_path)
    mutex = Lock()

    @app.middleware("http")
    async def local_only(request: Request, call_next):
        # Без CORS. Иностранная страница не должна запускать код через HTML-форму.
        if request.url.path.startswith("/api/"):
            origin = request.headers.get("origin")
            host = request.headers.get("host", "")
            # The Codespaces proxy terminates TLS and can rewrite Host to localhost.
            origins = {f"{request.url.scheme}://{host}"} if request.url.hostname in hosts[:2] else set()
            if forwarded_host:
                origins.add(f"https://{forwarded_host}")
            if (
                request.headers.get("x-ml-gym") != "1"
                or request.headers.get("sec-fetch-site") not in (None, "same-origin")
                or (origin is not None and origin not in origins)
            ):
                return PlainTextResponse("Только из локального интерфейса ML Gym", status_code=403)
        response = await call_next(request)
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Cache-Control"] = "no-store"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; style-src 'self' 'unsafe-inline'; "
            "img-src 'self' data:; frame-ancestors 'none'; base-uri 'none'; form-action 'none'"
        )
        return response

    app.add_middleware(TrustedHostMiddleware, allowed_hosts=hosts)

    @app.get("/api/state")
    def state():
        with mutex, store.connect(db_path) as db:
            return {**store.snapshot(db, mentor.available()), "codespace": bool(forwarded_host)}

    @app.get("/api/map")
    def skills():
        return roadmap()

    @app.get("/api/history/{attempt_id}")
    def previous(attempt_id: int):
        with store.connect(db_path) as db:
            session = store.active(db)
            require(
                not session or session["mode"] != "interview",
                "История откроется после завершения собеседования.",
            )
            a = store.one(db, "SELECT * FROM attempts WHERE id=?", attempt_id)
            if not a:
                raise HTTPException(404, "Попытка не найдена.")
            s = store.one(db, "SELECT * FROM sessions WHERE id=?", a["session_id"])
            require(s["ended"], "История откроется после завершения занятия.")
            return store.detail(db, a, s)

    @app.post("/api/do")
    def command(cmd: Command):
        with mutex, store.connect(db_path) as db:
            now = int(time.time())
            store.expire(db, now)
            db.commit()
            execute(db, cmd, now)
            if cmd.action == "save":
                return {"saved": True}
            return {**store.snapshot(db, mentor.available()), "codespace": bool(forwarded_host)}

    @app.get("/")
    def index():
        return FileResponse(ROOT / "ui" / "index.html")

    app.mount("/static", StaticFiles(directory=ROOT / "static", check_dir=False))
    return app
