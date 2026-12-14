"""Launcher regressions. No downloads, access to real profiles or service startup."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from distribution import launch


class TestLite(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.env = self.root / ".venv"
        self.python = self.env / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
        self.flag = self.env / launch.FLAG
        self.lock = self.root / "requirements.txt"
        self.lock.write_text("numpy==2.2.6\n", encoding="ascii")
        paths = patch.multiple(launch, ROOT=self.root, ENV=self.env)
        paths.start()
        self.addCleanup(paths.stop)

    def fake_venv(self, path, with_pip):
        self.assertEqual(path, self.env)
        self.assertTrue(with_pip)
        self.python.parent.mkdir(parents=True)
        self.python.touch()

    def test_second_launch_keeps_original_python_when_system_python_changes(self):
        with patch("venv.create", side_effect=self.fake_venv) as create, \
                patch("subprocess.run") as install, patch("subprocess.call", return_value=0) as run:
            with patch.object(launch.sys, "version_info", (3, 12, 10)):
                self.assertEqual(launch.lite(), 0)
            self.assertTrue(self.flag.is_file())
            install.reset_mock()
            with patch.object(launch.sys, "version_info", (3, 11, 2)):
                self.assertEqual(launch.lite(), 0)
            create.assert_called_once()
            install.assert_not_called()
            self.assertEqual(run.call_args.args[0][0], str(self.python))

    def test_interrupted_install_is_retried_without_overwriting_python(self):
        with patch("venv.create", side_effect=self.fake_venv) as create, \
                patch("subprocess.run") as install, patch("subprocess.call", return_value=0):
            install.side_effect = subprocess.CalledProcessError(1, "pip")
            with self.assertRaises(subprocess.CalledProcessError):
                launch.lite()
            self.assertFalse(self.flag.exists())
            install.side_effect = None
            self.assertEqual(launch.lite(), 0)
            self.assertTrue(self.flag.is_file())
            create.assert_called_once()
            self.assertTrue(all(call.args[0][0] == str(self.python) for call in install.call_args_list))

    def test_unknown_environment_is_left_untouched(self):
        self.fake_venv(self.env, True)
        self.flag.write_text("other-build", encoding="ascii")
        with patch("venv.create") as create, patch("subprocess.run") as install:
            with self.assertRaisesRegex(RuntimeError, "new empty folder"):
                launch.lite()
            create.assert_not_called()
            install.assert_not_called()
