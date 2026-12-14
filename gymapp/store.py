"""Локальная история. Снимки прогресса считаются по завершённым попыткам."""
from contextlib import contextmanager
import json
from pathlib import Path
import sqlite3
import time

from .planner import TASKS, day, profile, library, candidates, FINISHED

SCHEMA = """
CREATE TABLE IF NOT EXISTS sessions(
    id INTEGER PRIMARY KEY, mode TEXT NOT NULL, track TEXT NOT NULL,
    minutes INTEGER NOT NULL, started INTEGER NOT NULL, ended INTEGER,
    deadline INTEGER, ai INTEGER NOT NULL
);
CREATE UNIQUE INDEX IF NOT EXISTS only_one ON sessions((1)) WHERE ended IS NULL;
CREATE TABLE IF NOT EXISTS attempts(
    id INTEGER PRIMARY KEY, session_id INTEGER REFERENCES sessions(id), task_id TEXT NOT NULL,
    started INTEGER NOT NULL, finished INTEGER, outcome TEXT NOT NULL DEFAULT 'open',
    code TEXT NOT NULL, hints INTEGER NOT NULL DEFAULT 0, error_kind TEXT NOT NULL DEFAULT '',
    checks INTEGER NOT NULL DEFAULT 0, result TEXT NOT NULL DEFAULT '{}',
    source TEXT NOT NULL, reason TEXT NOT NULL, novel INTEGER NOT NULL,
    UNIQUE(session_id,task_id)
);
CREATE INDEX IF NOT EXISTS by_session ON attempts(session_id,id);
CREATE TABLE IF NOT EXISTS messages(
    id INTEGER PRIMARY KEY, attempt_id INTEGER REFERENCES attempts(id),
    kind TEXT NOT NULL, source TEXT NOT NULL, question TEXT NOT NULL, text TEXT NOT NULL
);
"""


@contextmanager
def connect(path):
    db = sqlite3.connect(path, timeout=8)
    db.row_factory = sqlite3.Row
    try:
        db.execute("PRAGMA foreign_keys=ON")
        with db:
            yield db
    finally:
        db.close()


def init(path):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with connect(path) as db:
        db.executescript(SCHEMA)


def rows(db, sql, *args):
    return [dict(r) for r in db.execute(sql, args)]


def one(db, sql, *args):
    row = db.execute(sql, args).fetchone()
    return dict(row) if row else None


def history(db):
    return rows(
        db,
        """SELECT a.id,a.session_id,a.task_id,a.started,a.finished,a.outcome,
        a.error_kind,a.checks,a.hints,a.novel,s.mode FROM attempts a
        JOIN sessions s ON a.session_id=s.id ORDER BY a.id""",
    )


def active(db):
    return one(db, "SELECT * FROM sessions WHERE ended IS NULL")


def latest(db, session_id):
    return one(db, "SELECT * FROM attempts WHERE session_id=? ORDER BY id DESC LIMIT 1", session_id)


def close_session(db, session, now, expired=False):
    # Прерванную тренировку можно закончить без фиктивной ошибки навыка.
    outcome = (
        "expired" if expired else ("skipped" if session["mode"] == "interview" else "abandoned")
    )
    db.execute(
        """UPDATE attempts SET finished=?, outcome=CASE WHEN
        json_extract(result,'$.status')='infra' THEN 'abandoned' ELSE ? END
        WHERE session_id=? AND outcome='open'""",
        (now, outcome, session["id"]),
    )
    db.execute("UPDATE sessions SET ended=? WHERE id=?", (now, session["id"]))


def expire(db, now):
    session = active(db)
    if session and session["deadline"] and session["deadline"] <= now:
        close_session(db, session, session["deadline"], True)


def card(attempt, mode, ended=False):
    """Никаких приватных входов и эталонов в ответе до разрешённого разбора."""
    t = TASKS[attempt["task_id"]]
    data = {key: t[key] for key in ("title", "minutes", "signature", "prompt", "level", "setup")}
    data["language"] = "sql" if "sql" in t else "python"
    if "sql" in t:
        data["setup"] = ""
        data["signature"] = "SQLite"
    if mode != "interview" or ended:
        data["sample"] = t.get("sample", t["cases"][0])
    data["library"] = library(t["skill"])
    data["placeholder"] = starter(t)
    data["plot"] = bool(t.get("plot"))
    if (mode != "interview" or ended) and attempt["outcome"] != "open":
        data["solution"] = t.get("sql", t["solution"])
    return data


def starter(t):
    if "sql" in t:
        return "-- Напиши один запрос SQLite\nSELECT "
    return t["setup"] + "\n\n\ndef " + t["signature"] + ":\n    # Твоё решение\n    pass\n"


def detail(db, a, s):
    out = dict(a)
    out["result"] = json.loads(a["result"])
    out["task"] = card(a, s["mode"], bool(s["ended"]))
    out["messages"] = rows(db, "SELECT * FROM messages WHERE attempt_id=? ORDER BY id", a["id"])
    return out


def snapshot(db, codex_available):
    now = int(time.time())
    expire(db, now)
    s = active(db)
    attempt = latest(db, s["id"]) if s else None
    hist = history(db)
    skills = profile(hist, now)
    sessions = rows(db, "SELECT * FROM sessions ORDER BY id DESC")
    by_id = {a["id"]: a for a in sessions}
    for item in sessions:
        item["attempts"] = []
    for a in hist:
        a["title"] = TASKS[a["task_id"]]["title"]
        a["skill"] = TASKS[a["task_id"]]["skill"]
        by_id[a["session_id"]]["attempts"].append(a)
    if s:
        s = by_id[s["id"]]
        pool, budget = candidates(s, hist, now)
        s["remaining"] = budget
        s["has_next"] = bool(pool)
    done = [a for a in hist if a["outcome"] in FINISHED]
    tests = [a for a in done if a["mode"] == "interview" and a["novel"]]
    days = {day(a["finished"]) for a in done}
    last_case = max((day(a["finished"]) for a in done if a["mode"] == "case"), default=None)
    start_day = min(days, default=day(now))
    stats = dict(
        total=len(done),
        solo=sum(a["outcome"] == "solo" for a in done),
        controls=len(tests),
        controls_passed=sum(a["outcome"] == "solo" for a in tests),
        unfinished=sum(a["outcome"] == "abandoned" for a in hist),
        due=sum(
            1
            for v in skills.values()
            if v["due_in"] is not None and v["due_in"] <= 0 and v["library"] != "LLM / NLP"
        ),
        active_days=[day(now) - i in days for i in range(6, -1, -1)],
        case_in=max(0, (last_case + 7 if last_case else start_day + 6) - day(now)),
    )
    return dict(
        now=now,
        session=s,
        current=detail(db, attempt, s) if attempt else None,
        stats=stats,
        sessions=[x for x in sessions if x["ended"]],
        skills=list(skills.values()),
        available=codex_available,
        task_count=len(TASKS),
    )
