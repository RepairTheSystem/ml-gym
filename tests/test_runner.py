"""Exercise execution from an isolated interpreter, including display and hidden inputs."""

import base64
import json
import os
from pathlib import Path
import unittest
from unittest.mock import patch

from exercises.numpy_labs import TASKS as NUMPY
from exercises.pandas_labs import TASKS as PANDAS
from exercises.torch_labs import TASKS as TORCH
from gymapp.runner import run_code


def first_example():
    return dict(
        setup="import numpy as np",
        signature="solve(x)",
        solution="def solve(x):\n    return x + 1",
        cases=["(np.array([1,2]),)", "(np.array([98765432]),)"],
    )


class TestRunner(unittest.TestCase):
    def test_preview_runs_only_public_case_without_reference(self):
        task = first_example()
        del task["solution"]
        task["cases"][1] = "1 / 0"
        result = run_code(task, "print(x)\ndisplay(x)\ndef solve(x): return x * 2", False)
        self.assertEqual(result["status"], "ran", result)
        self.assertEqual(result["stdout"].strip(), "[1 2]")
        self.assertEqual(
            result["outputs"],
            [{"kind": "text", "text": "[1 2]"}, {"kind": "text", "text": "[2 4]"}],
        )
        self.assertEqual((result["passed"], result["total"]), (0, 0))

    def test_preview_can_explore_without_function(self):
        result = run_code(PANDAS[0], "display(df.head(2))", False)
        self.assertEqual(result["status"], "ran", result)
        (table,) = result["outputs"]
        self.assertEqual(table["kind"], "table")
        self.assertEqual(len(table["rows"]), 2)
        self.assertEqual(len(table["columns"]), len(table["rows"][0]))
        self.assertEqual(table["columns"][0], "index")

    def test_hidden_arguments_are_never_rendered(self):
        code = """def solve(x):
    print(x)
    display(x)
    if len(x) == 1:
        raise ValueError(f'private {x}')
    return x + 1"""
        result = run_code(first_example(), code, True)
        self.assertEqual((result["status"], result["error_kind"]), ("error", "ValueError"))
        self.assertEqual((result["passed"], result["total"]), (1, 2))
        self.assertNotIn("98765432", json.dumps(result))
        self.assertNotIn("private", result["message"])
        self.assertIn("Строка 5", result["message"])

    def test_first_failed_private_check_keeps_only_public_stdout(self):
        task = first_example()
        task["solution"] = "def solve(x):\n    print('reference')\n    return x + 1"
        code = """def solve(x):
    import sys
    print(x)
    print(x, file=sys.stderr)
    display(x)
    return x + len(x) - 1"""
        result = run_code(task, code, True)
        self.assertEqual((result["status"], result["error_kind"]), ("failed", "values"))
        self.assertEqual((result["passed"], result["total"]), (1, 2))
        self.assertEqual(result["stdout"], "[1 2]\n[1 2]\n")
        self.assertNotIn("98765432", json.dumps(result))
        self.assertNotIn("reference", json.dumps(result))

    def test_public_runtime_and_syntax_errors_have_locations(self):
        for code, kind in [
            ("def solve(x):\n    return 1/0", "ZeroDivisionError"),
            ("def solve(x)\n    pass", "SyntaxError"),
        ]:
            with self.subTest(kind=kind):
                result = run_code(first_example(), code, True)
                self.assertEqual((result["status"], result["error_kind"]), ("error", kind))
                self.assertIn("Строка", result["message"])
                self.assertNotIn("worker.py", result["message"])

    def test_reference_uses_fresh_input(self):
        result = run_code(first_example(), "def solve(x):\n    x += 1\n    return x", True)
        self.assertEqual(result["status"], "passed", result)
        self.assertEqual(result["passed"], 2)

    def test_wrong_shape_and_values_have_different_feedback(self):
        for expression, kind in [("x[:, None] + 1", "shape"), ("x + 2", "values")]:
            result = run_code(first_example(), "def solve(x): return " + expression, True)
            self.assertEqual((result["status"], result["error_kind"]), ("failed", kind))
            self.assertNotIn("return x + 1", result["message"])

    def test_torch_accepts_correct_gradient(self):
        task = next(t for t in TORCH if t["skill"] == "torch.autograd")
        result = run_code(task, task["solution"], True)
        self.assertEqual(result["status"], "passed", result)
        self.assertEqual(result["passed"], len(task["cases"]))

    def test_pandas_checks_index_and_allows_name_and_dtype(self):
        task = dict(
            setup="import pandas as pd",
            signature="solve(s)",
            cases=["(pd.Series([1, 2], index=[11, 12], name='n'),)"],
            solution="def solve(s): return s",
        )
        good = run_code(task, "def solve(s): return s.astype(float).rename('other')", True)
        bad = run_code(task, "def solve(s): return s.reset_index(drop=True)", True)
        self.assertEqual(good["status"], "passed", good)
        self.assertEqual((bad["status"], bad["error_kind"]), ("failed", "index"))

    def test_preview_plot_is_a_png(self):
        result = run_code(NUMPY[0], "import matplotlib.pyplot as plt\nplt.plot([1, 2])", False)
        self.assertEqual(result["status"], "ran", result)
        (output,) = result["outputs"]
        self.assertEqual(output["kind"], "image")
        self.assertTrue(base64.b64decode(output["data"]).startswith(b"\x89PNG"))

    def test_font_index_is_copied_to_each_private_workdir(self):
        code = """
from pathlib import Path
import os
assert Path(os.environ['MPLCONFIGDIR']).resolve() == Path.cwd()
index = Path('fontlist-v123.json')
assert index.read_bytes() == b'original'
index.write_bytes(b'changed')
# matplotlib
"""
        with patch("gymapp.runner.prepare_fonts", return_value={"fontlist-v123.json": b"original"}):
            for _ in range(2):
                result = run_code(first_example(), code, False)
                self.assertEqual(result["status"], "ran", result)

    def test_private_process_and_capped_output(self):
        with patch.dict(os.environ, {"MLGYM_TEST_SECRET": "no", "PYTHONPATH": "private"}):
            result = run_code(
                first_example(),
                """
import sys, os
assert sys.flags.isolated
assert 'MLGYM_TEST_SECRET' not in os.environ and 'PYTHONPATH' not in os.environ
assert os.environ['MPLBACKEND'] == 'Agg'
print(os.getcwd())
print('x' * 30000)
for _ in range(100):
    display('x' * 10000)
""",
                False,
            )
        self.assertEqual(result["status"], "ran", result["message"])
        folder = Path(result["stdout"].splitlines()[0])
        self.assertFalse(folder.exists())
        self.assertLessEqual(len(result["stdout"]), 12_010)
        self.assertLessEqual(len(result["outputs"]), 8)
        self.assertLessEqual(len(result["outputs"][0]["text"]), 4000)

    def test_timeout(self):
        with patch("gymapp.runner.TIMEOUT_SECONDS", 0.5):
            result = run_code(first_example(), "while True: pass", False)
        self.assertEqual((result["status"], result["error_kind"]), ("infra", "timeout"))

    def test_broken_reference_is_not_a_learner_failure(self):
        task = first_example()
        task["solution"] = "def solve(x): raise RuntimeError('do not reveal')"
        result = run_code(task, "def solve(x): return x", True)
        self.assertEqual(result["status"], "infra")
        self.assertNotIn("do not reveal", json.dumps(result))
