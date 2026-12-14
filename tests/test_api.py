"""Exercise the local HTTP API and SQLite store. No live tutor calls."""

from datetime import datetime
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from gymapp import server, store
from gymapp.planner import TASKS


BASE = "http://127.0.0.1:8765"
PASSED = {"status": "passed", "passed": 3, "total": 3}


def skill(state, key):
    return next(s for s in state["skills"] if s["skill"] == key)


class TestAPI(unittest.TestCase):
    def setUp(self):
        self.path = Path(self.enterContext(tempfile.TemporaryDirectory())) / "gym.db"
        self.now = int(datetime(2026, 2, 2, 12).timestamp())
        clock = SimpleNamespace(time=lambda: self.now)
        for module in (server, store):
            self.enterContext(patch.object(module, "time", clock))
        self.enterContext(patch.object(server.mentor, "available", return_value=True))
        self.ask = self.enterContext(patch.object(server.mentor, "ask"))
        self.ask.return_value = {"source": "codex", "text": "Проверь границы.", "task_id": ""}
        self.restart()

    def restart(self):
        if hasattr(self, "http"):
            self.http.close()
        self.http = TestClient(
            server.create_app(self.path), base_url=BASE, headers={"x-ml-gym": "1"}
        )
        self.addCleanup(self.http.close)

    def state(self):
        response = self.http.get("/api/state")
        self.assertEqual(response.status_code, 200, response.text)
        return response.json()

    def command(self, action, attempt=0, expected=200, **kwargs):
        response = self.http.post("/api/do", json=dict(action=action, attempt=attempt, **kwargs))
        self.assertEqual(response.status_code, expected, response.text)
        return response.json()

    def test_protect_state_and_mutations_from_foreign_pages(self):
        with TestClient(server.create_app(self.path), base_url=BASE) as plain:
            self.assertEqual(plain.get("/api/state").status_code, 403)
            self.assertEqual(plain.post("/api/do", json={"action": "start"}).status_code, 403)
        for headers in (
            {"origin": "https://example.com"},
            {"origin": "null"},
            {"sec-fetch-site": "cross-site"},
            {"x-ml-gym": "0"},
        ):
            with self.subTest(headers=headers):
                result = self.http.post("/api/do", headers=headers, json={"action": "start"})
                self.assertEqual(result.status_code, 403)
        self.assertEqual(
            self.http.get("/api/state", headers={"host": "example.com"}).status_code, 400
        )
        local = self.http.get(
            "/api/state", headers={"origin": BASE, "sec-fetch-site": "same-origin"}
        )
        self.assertEqual(local.status_code, 200)
        self.assertIsNone(local.json()["session"])
        self.assertEqual(local.headers["cache-control"], "no-store")
        self.assertEqual(local.headers["x-frame-options"], "DENY")

    def test_real_numpy_preview_failure_repair_and_restart(self):
        state = self.command("start", minutes=35)
        a = state["current"]
        self.assertEqual(a["task_id"], "np-item-scores")
        self.assertNotIn("solution", a["task"])
        self.assertNotIn("cases", a["task"])
        aid = a["id"]
        draft = "def solve(scores):\n    return scores"
        self.command("save", aid, code=draft)
        self.restart()
        self.assertEqual(self.state()["current"]["code"], draft)
        preview = self.command("run", aid)
        self.assertEqual(preview["current"]["result"]["status"], "ran")
        self.assertEqual(preview["current"]["checks"], 0)
        failed = self.command("check", aid)
        self.assertEqual(failed["current"]["result"]["status"], "failed")
        self.assertEqual(failed["current"]["error_kind"], "shape")
        self.assertEqual(failed["stats"]["total"], 0)
        self.assertEqual(failed["current"]["outcome"], "open")
        self.command("next", aid, expected=409)
        passed = self.command(
            "check", aid, code="def solve(scores):\n    return scores.mean(axis=0)"
        )
        self.assertEqual(passed["current"]["outcome"], "solo")
        self.assertEqual(passed["current"]["checks"], 2)
        self.assertEqual(skill(passed, "np.axis")["last_error"], "shape")
        self.assertEqual(skill(passed, "np.axis")["due_in"], 2)
        self.command("check", aid, expected=409)
        self.command("finish", aid)
        self.now += 2 * 86400
        self.restart()
        saved = self.state()
        self.assertEqual(
            (saved["stats"]["total"], saved["stats"]["solo"], saved["stats"]["due"]), (1, 1, 1)
        )
        self.assertEqual(
            self.http.get(f"/api/history/{aid}").json()["code"], passed["current"]["code"]
        )
        repeat = self.command("start")["current"]
        self.assertNotEqual(repeat["task_id"], a["task_id"])
        self.assertEqual(TASKS[repeat["task_id"]]["skill"], "np.axis")
        self.ask.assert_not_called()

    def test_real_pandas_hints_are_persistent_and_mean_assisted_success(self):
        a = self.command("start", track="pd")["current"]
        task = TASKS[a["task_id"]]
        aid = a["id"]
        for i, text in enumerate(task["hints"], 1):
            current = self.command("hint", aid)["current"]
            self.assertEqual(current["hints"], i)
            self.assertEqual(current["messages"][-1]["text"], text)
            self.assertEqual(current["messages"][-1]["source"], "local")
        self.command("hint", aid, expected=409)
        self.restart()
        passed = self.command("check", aid, code=task["solution"])
        self.assertEqual(passed["current"]["outcome"], "assisted")
        self.assertEqual(passed["stats"]["solo"], 0)
        self.assertEqual(skill(passed, task["skill"])["due_in"], 1)
        self.assertEqual(len(passed["current"]["messages"]), 3)
        self.ask.assert_not_called()

    def test_show_skip_and_stale_attempt_do_not_count_as_solved(self):
        aid = self.command("start")["current"]["id"]
        self.command("start", expected=409)
        shown = self.command("show", aid)["current"]
        self.assertEqual(shown["outcome"], "shown")
        self.assertIn("solution", shown["task"])
        self.command("hint", aid, expected=409)
        self.command("check", aid, expected=409)
        second = self.command("next", aid)["current"]
        self.command("save", aid, code="stale", expected=409)
        self.assertEqual(self.state()["current"]["code"], second["code"])
        skipped = self.command("skip", second["id"])
        self.assertEqual(skipped["current"]["outcome"], "skipped")
        self.assertEqual((skipped["stats"]["total"], skipped["stats"]["solo"]), (2, 0))

    def test_ai_choice_uses_shortlist_and_remembers_previous_help(self):
        def choose(action, payload):
            self.assertEqual(action, "choose")
            self.assertGreater(len(payload["candidates"]), 1)
            picked = payload["candidates"][1]
            return {"source": "codex", "text": "Пора сменить контекст.", "task_id": picked["id"]}

        self.ask.side_effect = choose
        state = self.command("start", ai=True)
        first = state["current"]
        payload = self.ask.call_args.args[1]
        self.assertEqual(first["task_id"], payload["candidates"][1]["id"])
        self.assertEqual((first["source"], first["reason"]), ("codex", "Пора сменить контекст."))
        self.assertEqual(payload["memory"], [])
        self.assertTrue(
            all("solution" not in c and "cases" not in c for c in payload["candidates"])
        )
        self.command("show", first["id"])
        self.command("next", first["id"])
        payload = self.ask.call_args.args[1]
        self.assertEqual(payload["memory"][-1]["task_id"], first["task_id"])
        self.assertEqual(payload["memory"][-1]["outcome"], "shown")
        self.assertEqual(
            payload["remaining"], state["session"]["minutes"] - first["task"]["minutes"]
        )

    def test_model_failure_does_not_mark_unseen_help_as_used(self):
        self.ask.return_value = {"source": "offline", "task_id": "", "text": "Нет соединения."}
        a = self.command("start", ai=True)["current"]
        self.assertEqual(a["source"], "local")
        reviewed = self.command("review", a["id"])["current"]
        self.assertEqual(reviewed["messages"][-1]["source"], "offline")
        with patch.object(server, "run_code", return_value=PASSED):
            state = self.command("check", a["id"])
        self.assertEqual(state["current"]["outcome"], "solo")
        self.ask.return_value = {"source": "codex", "task_id": "", "text": "Какая сложность?"}
        reviewed = self.command("followup", a["id"])
        self.assertEqual(reviewed["stats"]["solo"], 1)
        self.assertEqual(reviewed["current"]["outcome"], "solo")

    def test_success_after_followup_is_assisted_even_if_ai_later_disabled(self):
        aid = self.command("start")["current"]["id"]
        self.command("ai", aid, ai=True)
        state = self.command("followup", aid, question="Что я упустил?")
        self.assertEqual(state["current"]["messages"][-1]["source"], "codex")
        self.assertEqual(self.ask.call_args.args[1]["question"], "Что я упустил?")
        self.command("ai", aid, ai=False)
        with patch.object(server, "run_code", return_value=PASSED):
            state = self.command("check", aid)
        self.assertEqual(state["current"]["outcome"], "assisted")
        self.assertEqual(state["stats"]["solo"], 0)

    def test_review_after_autosave_does_not_attribute_old_failure_to_new_code(self):
        aid = self.command("start")["current"]["id"]
        self.command("ai", aid, ai=True)
        error = {"status": "failed", "message": "Ожидался вектор", "error_kind": "shape"}
        with patch.object(server, "run_code", return_value=error):
            self.command("check", aid, code="invalid")
        self.command("save", aid, code="changed")
        self.command("review", aid, code="changed")
        payload = self.ask.call_args.args[1]
        self.assertEqual(payload["code"], "changed")
        self.assertEqual(payload["result"], {})
        self.assertEqual(self.state()["current"]["error_kind"], "shape")

    def test_interview_forbids_assistance_until_finished_and_counts_novel_control(self):
        attempt = self.command("start", mode="interview", minutes=30, ai=True)["current"]
        aid = attempt["id"]
        self.assertNotIn("solution", attempt["task"])
        self.assertEqual(self.http.get(f"/api/history/{aid}").status_code, 409)
        for action in ("hint", "show", "review", "followup"):
            with self.subTest(action=action):
                self.command(action, aid, ai=True, expected=409)
        self.ask.assert_not_called()
        with patch.object(server, "run_code", return_value=PASSED):
            passed = self.command("check", aid)
        self.assertNotIn("solution", passed["current"]["task"])
        done = self.command("finish", aid)
        self.assertEqual((done["stats"]["controls_passed"], done["stats"]["controls"]), (1, 1))
        self.assertIn("solution", self.http.get(f"/api/history/{aid}").json()["task"])
        self.command("review", aid, ai=True)
        self.ask.assert_called_once()
        self.assertEqual(self.state()["stats"]["solo"], 1)

    def test_past_review_cannot_be_used_for_live_interview_assistance(self):
        prior = self.command("start")["current"]["id"]
        self.command("show", prior)
        self.command("finish", prior)
        self.command("start", mode="interview")
        self.assertEqual(self.http.get(f"/api/history/{prior}").status_code, 409)
        self.command("followup", prior, question="Дай подсказку.", ai=True, expected=409)
        self.ask.assert_not_called()

    def test_abandoned_task_is_familiar_without_recording_a_failure(self):
        current = self.command("start")["current"]
        done = self.command("finish", current["id"])
        stats = done["stats"]
        self.assertEqual((stats["total"], stats["unfinished"], stats["due"]), (0, 1, 0))
        self.restart()
        summary = skill(self.state(), TASKS[current["task_id"]]["skill"])
        self.assertIn(current["task_id"], summary["seen"])
        self.assertIsNone(summary["due_in"])
        self.assertEqual(summary["total"], 0)

    def test_interview_repeat_is_excluded_even_when_solved(self):
        # Seed a user who has already opened every exercise in an earlier session.
        with store.connect(self.path) as db:
            previous = db.execute(
                "INSERT INTO sessions(mode,track,minutes,started,ended,ai) VALUES('practice','',35,?,?,0)",
                (self.now - 3600, self.now - 1200),
            ).lastrowid
            db.executemany(
                """INSERT INTO attempts(session_id,task_id,started,finished,outcome,code,source,reason,novel)
                   VALUES(?,?,?,?,'abandoned','','local','',1)""",
                [(previous, key, self.now - 3000, self.now - 1200) for key in TASKS],
            )
        current = self.command("start", mode="interview")["current"]
        self.assertFalse(current["novel"])
        with patch.object(server, "run_code", return_value=PASSED):
            self.command("check", current["id"])
        stats = self.command("finish", current["id"])["stats"]
        self.assertEqual((stats["solo"], stats["controls_passed"], stats["controls"]), (1, 0, 0))

    def test_interview_deadline_survives_restart_and_late_submission(self):
        state = self.command("start", mode="interview", minutes=30)
        aid = state["current"]["id"]
        deadline = self.now + 1800
        self.assertEqual(state["session"]["deadline"], deadline)
        self.now = deadline - 1
        self.command("save", aid, code="last draft")
        self.restart()
        self.assertEqual(self.state()["current"]["code"], "last draft")
        self.now = deadline
        with patch.object(server, "run_code") as run:
            self.command("check", aid, code="too late", expected=409)
            run.assert_not_called()
        state = self.state()
        self.assertIsNone(state["session"])
        self.assertEqual((state["stats"]["controls_passed"], state["stats"]["controls"]), (0, 1))
        detail = self.http.get(f"/api/history/{aid}").json()
        self.assertEqual(
            (detail["outcome"], detail["finished"], detail["code"]),
            ("expired", deadline, "last draft"),
        )

    def test_interview_environment_failure_excluded_from_control_denominator(self):
        aid = self.command("start", mode="interview")["current"]["id"]
        with patch.object(
            server, "run_code", return_value={"status": "infra", "error_kind": "infra"}
        ):
            self.command("check", aid)
        self.now += 3600
        state = self.state()
        self.assertIsNone(state["session"])
        self.assertEqual(state["stats"]["unfinished"], 1)
        self.assertEqual((state["stats"]["total"], state["stats"]["controls"]), (0, 0))

    def test_weekly_case_is_one_nlp_exercise(self):
        case = self.command("start", mode="case", track="np")
        self.assertEqual(case["current"]["task"]["library"], "LLM / NLP")
        self.assertFalse(case["session"]["has_next"])
        aid = case["current"]["id"]
        with patch.object(server, "run_code", return_value=PASSED):
            self.command("check", aid)
        result = self.command("next", aid)
        self.assertIsNone(result["session"])
        self.assertEqual(result["stats"]["case_in"], 7)
        self.now += 7 * 86400
        self.assertEqual(self.state()["stats"]["case_in"], 0)

    def test_sql_accepts_plain_sql_only_on_synthetic_data(self):
        a = self.command("start", track="sql")["current"]
        self.assertEqual(a["task"]["language"], "sql")
        self.assertNotIn("make_db(", a["code"])
        expected = TASKS[a["task_id"]]["sql"]
        self.assertNotIn(expected, str(a["task"]))
        first = self.command("check", a["id"], code="select 123 as x")["current"]
        self.assertEqual(first["result"]["status"], "failed")
        solution = self.command("check", a["id"], code=expected)["current"]
        self.assertEqual(solution["result"]["status"], "passed")
        self.assertEqual(solution["result"]["outputs"][0]["kind"], "table")
        self.assertEqual(solution["task"]["solution"], expected)

    def test_mentor_followup_remembers_just_this_attempt(self):
        a = self.command("start", ai=True)["current"]
        self.command("followup", a["id"], question="Как проверить размер?")
        self.command("followup", a["id"], question="А длину?")
        payload = self.ask.call_args.args[1]
        self.assertEqual(
            payload["dialog"], [{"question": "Как проверить размер?", "text": "Проверь границы."}]
        )
        self.command("skip", a["id"])
        b = self.command("next", a["id"])["current"]
        self.command("followup", b["id"], question="В чём ошибка?")
        self.assertEqual(self.ask.call_args.args[1]["dialog"], [])
