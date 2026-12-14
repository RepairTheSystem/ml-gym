"""No network or CLI calls. The standalone smoke test lives in scripts/."""

import json
import os
from pathlib import Path
import subprocess
import unittest
from unittest.mock import patch

from gymapp import mentor


class MentorTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.dict(os.environ, ML_GYM_OFFLINE="0", SOME_PRIVATE_KEY="private"))
        self.which = self.enterContext(patch.object(mentor.shutil, "which", return_value="codex"))
        self.run = self.enterContext(patch.object(mentor.subprocess, "run"))
        self.choice = {
            "remaining": 6,
            "candidates": [
                {"id": "short", "minutes": 6, "title": "Оценки", "solution": "hidden"},
                {"id": "long", "minutes": 7, "title": "Сложная задача"},
            ],
            "memory": [{"task_id": "prev", "skill": "pd.select", "code": "hidden"}],
        }

    def assert_offline(self, result):
        self.assertEqual(set(result), {"source", "text", "task_id"})
        self.assertEqual(result["source"], "offline")
        self.assertEqual(result["task_id"], "")
        self.assertTrue(result["text"])
        self.assertNotIn("private", result["text"])

    def test_disabled_or_missing(self):
        self.assertTrue(mentor.available())
        with patch.dict(os.environ, ML_GYM_OFFLINE="1"):
            self.assertFalse(mentor.available())
            self.assert_offline(mentor.ask("choose", self.choice))
        self.which.return_value = None
        self.assertFalse(mentor.available())
        self.assert_offline(mentor.ask("review", {}))
        self.run.assert_not_called()

    def test_invalid_requests_do_not_call_cli(self):
        self.assert_offline(mentor.ask("unknown", {}))
        self.assert_offline(mentor.ask("choose", {}))
        self.assert_offline(mentor.ask("choose", {**self.choice, "remaining": 4}))
        self.run.assert_not_called()

    def test_choice_limited_to_time_and_catalog(self):
        def check_call(args, **kwargs):
            self.assertFalse(kwargs["shell"])
            self.assertEqual(kwargs["timeout"], mentor.TIMEOUT_SECONDS)
            self.assertNotIn("SOME_PRIVATE_KEY", kwargs["env"])
            self.assertEqual(list(Path(kwargs["cwd"]).iterdir()), [])
            self.assertEqual(args[:2], ["codex", "exec"])
            self.assertEqual(args[-1], "-")
            self.assertEqual(args[args.index("--sandbox") + 1], "read-only")
            for flag in ("--ignore-user-config", "--ephemeral", "--skip-git-repo-check"):
                self.assertIn(flag, args)
            schema = Path(args[args.index("--output-schema") + 1])
            props = json.loads(schema.read_text(encoding="utf-8"))["properties"]
            self.assertEqual(props["task_id"]["enum"], ["short"])
            prompt = kwargs["input"].decode("utf-8")
            self.assertIn("Оценки", prompt)
            self.assertNotIn("hidden", prompt)
            self.assertNotIn("Сложная задача", prompt)
            return subprocess.CompletedProcess(
                args, 0, '{"task_id":"short","text":"Повторим отбор."}'.encode()
            )

        self.run.side_effect = check_call
        response = mentor.ask("choose", self.choice)
        self.assertEqual(
            response, {"source": "codex", "task_id": "short", "text": "Повторим отбор."}
        )
        self.assertFalse(Path(self.run.call_args.kwargs["cwd"]).exists())
        self.run.assert_called_once()

    def test_context_keeps_only_requested_help_and_checked_result(self):
        payload = {
            "title": "Фильтрация",
            "prompt": "Выбери ответы",
            "code": "# ввод & команда",
            "question": "Как проверить границу?",
            "level": 2,
            "hint": "Сравни с порогом.",
            "result": {
                "status": "failed",
                "passed": 1,
                "message": "Ожидалось 2 строки",
                "stdout": "hidden",
                "outputs": ["hidden"],
            },
            "solution": "hidden",
            "cases": ["hidden"],
            "memory": self.choice["memory"],
        }
        self.run.return_value.stdout = '{"task_id":"","text":"Проверь индекс."}'.encode()
        for action in ("hint", "review", "followup"):
            with self.subTest(action=action):
                self.assertEqual(mentor.ask(action, payload)["source"], "codex")
                args, kwargs = self.run.call_args
                data = kwargs["input"].decode("utf-8")
                self.assertNotIn(payload["code"], args[0])
                self.assertIn(payload["code"], data)
                self.assertNotIn("hidden", data)
                self.assertIn("Ожидалось 2 строки", data)
                self.assertEqual(payload["hint"] in data, action == "hint")
                self.assertEqual(payload["question"] in data, action == "followup")

    def test_invalid_or_excessive_output(self):
        for value in (
            b"not JSON",
            b"null",
            b"[]",
            b"{}",
            b'{"text":"ok","task_id":"long"}',
            b'{"text":" ","task_id":"short"}',
            b'{"text":3,"task_id":"short"}',
            b'{"text":"def solve(x): return x","task_id":"short"}',
        ):
            with self.subTest(value=value):
                self.run.return_value.stdout = value
                self.assert_offline(mentor.ask("choose", self.choice))

    def test_history_prefers_recent_attempts_and_includes_due_reason(self):
        self.choice["memory"] = [{"task_id": str(i)} for i in range(13)]
        self.choice["candidates"][0].update(due_in=-2, error_kind="shape", new=True)
        self.run.return_value.stdout = '{"task_id":"short","text":"Повторим отбор."}'.encode()
        mentor.ask("choose", self.choice)
        context = json.loads(self.run.call_args.kwargs["input"].decode().rsplit("\n\n", 1)[1])
        self.assertEqual(
            [row["task_id"] for row in context["memory"]], [str(i) for i in range(1, 13)]
        )
        self.assertEqual(context["candidates"][0]["due_in"], -2)

    def test_cli_failures_preserve_privacy(self):
        for error in (
            OSError("private"),
            subprocess.TimeoutExpired("private", 1),
            subprocess.CalledProcessError(1, "private", stderr="private"),
        ):
            with self.subTest(error=error):
                self.run.side_effect = error
                self.assert_offline(mentor.ask("review", {}))
