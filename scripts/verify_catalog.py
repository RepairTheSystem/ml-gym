"""Re-run each reference through the same local Python worker as learner code."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from gymapp.planner import CARDS, LABELS
from gymapp.runner import run_code


def verify(task):
    assert task["skill"] in LABELS, task
    assert len(task["hints"]) == 3 and all(task["hints"]), task
    assert len(task["cases"]) >= 3, task
    assert task["solution"].startswith("def " + task["signature"] + ":"), task
    result = run_code(task, task["solution"], True)
    assert result["status"] == "passed", (task["id"], result["message"])
    assert result["passed"] == len(task["cases"]), task["id"]
    if task.get("plot"):
        assert any(out["kind"] == "image" for out in result["outputs"]), task["id"]
    return result["passed"]


def reject_constant(task):
    """A solution returning only the visible result must fail on another input."""
    code = task["solution"] + "\nconstant = solve(*" + task["cases"][0] + ")\n"
    code += "def solve(*args):\n    return constant"
    result = run_code(task, code, True)
    assert result["status"] == "failed" and result["passed"] >= 1, (
        task["id"],
        result["status"],
        result["message"],
    )
    return 1


if __name__ == "__main__":
    doc = Path(__file__).resolve().parents[1] / "docs" / "skills.md"
    ids = re.findall(r"^\| .(\w+\.\w+). \|", doc.read_text(encoding="utf-8"), re.MULTILINE)
    skills = Counter(t["skill"] for t in CARDS)
    assert len(ids) == len(set(ids)) and set(skills).issubset(ids)
    print("Skills:", len(skills), "in practice,", len(ids), "on the map", flush=True)
    total = 0
    negative = "--negative" in sys.argv
    with ThreadPoolExecutor(max_workers=3) as pool:
        for task, number in zip(CARDS, pool.map(reject_constant if negative else verify, CARDS)):
            total += number
            print(task["id"], number, "OK", flush=True)
    if negative:
        print("Rejected constant solution for", total, "tasks.")
    else:
        print("Passed", len(CARDS), "tasks,", total, "inputs.")
