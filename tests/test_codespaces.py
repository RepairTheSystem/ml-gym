"""Simulate private port forwarding without contacting GitHub or a live tutor."""
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from gymapp.server import codespace_host, create_app


class CodespacesTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.dict(os.environ, CODESPACES="true", CODESPACE_NAME="lesson-test-123",
                                    GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN="app.github.dev",
                                    ML_GYM_OFFLINE="1"))
        self.host = codespace_host(8765)
        self.assertEqual(self.host, "lesson-test-123-8765.app.github.dev")
        self.origin = "https://" + self.host
        self.headers = {"x-ml-gym": "1", "sec-fetch-site": "same-origin", "origin": self.origin}

    def client(self, name, host, base="http://127.0.0.1:8765"):
        app = create_app(self.root / name, forwarded_host=host)
        return self.enterContext(TestClient(app, base_url=base, headers=self.headers))

    def test_forwarded_post_and_separate_profiles(self):
        for index, base in enumerate(("http://" + self.host, "http://localhost:8765",
                                      "http://127.0.0.1:8765")):
            with self.subTest(base=base):
                api = self.client(str(index), self.host, base)
                state = api.get("/api/state").json()
                self.assertIsNone(state["session"])
                self.assertTrue(state["codespace"])
                self.assertFalse(state["available"])
                lesson = api.post("/api/do", json={"action": "start"}).json()
                self.assertTrue(lesson["codespace"])
                current = lesson["current"]
                self.assertEqual(current["task_id"], "np-item-scores")
                if index == 0:
                    result = api.post("/api/do", json={
                        "action": "check", "attempt": current["id"],
                        "code": "def solve(scores):\n    return scores.mean(axis=0)",
                    }).json()
                    self.assertEqual(result["current"]["result"]["status"], "passed")
                    self.assertEqual(result["stats"]["solo"], 1)

    def test_cross_origin_and_unrelated_forwarders_are_rejected(self):
        api = self.client("cloud", self.host, "http://" + self.host)
        for origin in ("http://" + self.host, "https://other-8765.app.github.dev",
                       self.origin + ".example.org", self.origin.replace("8765", "9999"), "null"):
            self.assertEqual(api.post("/api/do", json={"action": "start"},
                                      headers={"origin": origin}).status_code, 403)
        self.assertEqual(api.get("/api/state", headers={"host": "other-8765.app.github.dev"}).status_code, 400)
        self.assertEqual(api.get("/api/state", headers={"sec-fetch-site": "cross-site"}).status_code, 403)
        self.assertEqual(api.get("/api/state", headers={"x-ml-gym": "0"}).status_code, 403)
        self.assertIsNone(api.get("/api/state").json()["session"])

    def test_local_server_keeps_local_only_policy(self):
        with patch.dict(os.environ, CODESPACES="false"):
            self.assertIsNone(codespace_host(8765))
            local = self.client("local", None)
            self.assertEqual(local.get("/api/state").status_code, 403)
            self.assertEqual(local.get("/api/state", headers={"host": self.host}).status_code, 400)
        with patch.dict(os.environ, GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN="*.example.org"):
            with self.assertRaises(ValueError):
                codespace_host(8765)
