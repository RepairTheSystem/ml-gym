"""Deterministic scheduling across days, contexts and time budgets."""

from datetime import datetime, timedelta
import unittest

from gymapp.planner import INTRO, TASKS, candidates, memory, profile


def stamp(days=0):
    return int((datetime(2026, 2, 2, 12) + timedelta(days=days)).timestamp())


def attempt(task_id, days=0, outcome="solo", session_id=1, **fields):
    return {
        "task_id": task_id,
        "session_id": session_id,
        "started": stamp(days) - 300,
        "finished": stamp(days) if outcome != "open" else None,
        "outcome": outcome,
        "error_kind": "",
        "hints": 0,
        **fields,
    }


def session(mode="practice", minutes=35, track=""):
    return {"id": 2, "mode": mode, "minutes": minutes, "track": track}


class TestPlanner(unittest.TestCase):
    def test_optional_topics_are_opt_in_even_if_overdue(self):
        for topic in ("sql", "rec", "ml"):
            first = candidates(session(track=topic), [], stamp())[0][0]["id"]
            self.assertTrue(TASKS[first]["skill"].startswith(topic + "."))
            hist = [attempt(first, outcome="assisted")]
            for mode in ("practice", "interview"):
                options, _ = candidates(session(mode=mode), hist, stamp(4))
                self.assertTrue(options)
                self.assertTrue(
                    all(t["skill"].split(".")[0] not in ("sql", "ml", "rec") for t in options)
                )

    def test_first_lesson_includes_intro_and_fits_budget(self):
        history = []
        for _ in range(len(INTRO) + 1):
            options, remaining = candidates(session(), history, stamp())
            self.assertEqual(remaining, 35 - sum(TASKS[a["task_id"]]["minutes"] for a in history))
            if not options:
                break
            self.assertTrue(all(0 < row["minutes"] <= remaining for row in options))
            self.assertTrue(all(row["new"] for row in options))
            history.append(attempt(options[0]["id"], session_id=2))
        self.assertCountEqual([a["task_id"] for a in history], INTRO)

    def test_only_finished_attempts_inform_mastery_and_memory(self):
        hist = [
            attempt("pd-paid-cities", outcome="abandoned"),
            attempt("pd-review-queue", outcome="open"),
        ]
        state = profile(hist, stamp())["pd.select"]
        self.assertEqual(state["total"], 0)
        self.assertIsNone(state["due_in"])
        self.assertEqual(memory(hist, stamp()), [])

    def test_spacing_uses_new_context_and_actual_calendar_days(self):
        hist = [attempt("pd-category-score", outcome="assisted", hints=2)]
        self.assertEqual(profile(hist, stamp())["pd.transform"]["due_in"], 1)
        hist.append(attempt("pd-order-share", days=1))
        self.assertEqual(profile(hist, stamp(1))["pd.transform"]["due_in"], 2)
        hist.append(attempt("pd-price-delta", days=3))
        state = profile(hist, stamp(4))["pd.transform"]
        self.assertEqual((state["stage"], state["due_in"]), (2, 6))
        self.assertEqual((state["total"], state["solo"], state["assisted"]), (3, 2, 1))
        # Repetition at the due date renews the interval at the same stage.
        hist.append(attempt("pd-price-delta", days=10))
        state = profile(hist, stamp(10))["pd.transform"]
        self.assertEqual((state["stage"], state["due_in"]), (2, 7))
        self.assertEqual(len(state["seen"]), 3)

    def test_early_practice_does_not_push_the_due_date(self):
        hist = [
            attempt("pd-paid-cities"),
            attempt("pd-review-queue"),
            attempt("pd-stock-labels", days=1),
        ]
        s = profile(hist, stamp(1))["pd.select"]
        self.assertEqual((s["stage"], s["due_in"]), (1, 1))
        self.assertEqual(profile(hist, stamp(4))["pd.select"]["due_in"], -2)

    def test_four_independent_transfers_reach_thirty_days_after_initial_hint(self):
        hist = [attempt("pd-category-score", outcome="assisted", hints=1)]
        for stage, (day, interval) in enumerate(((1, 2), (3, 7), (10, 14), (24, 30)), 1):
            options, _ = candidates(session(track="pd"), hist, stamp(day))
            self.assertEqual([row["skill"] for row in options], ["pd.transform"])
            task_id = options[0]["id"]
            self.assertNotIn(task_id, {row["task_id"] for row in hist})
            hist.append(attempt(task_id, days=day, session_id=10 + stage))
            state = profile(hist, stamp(day))["pd.transform"]
            self.assertEqual((state["stage"], state["due_in"]), (stage, interval))
        self.assertEqual(profile(hist, stamp(54))["pd.transform"]["due_in"], 0)

    def test_next_day_after_help_or_expiry_prioritizes_a_different_context(self):
        for outcome in ("assisted", "shown", "skipped", "expired"):
            with self.subTest(outcome=outcome):
                hist = [
                    attempt("pd-paid-cities"),
                    attempt("pd-review-queue", 2, outcome, hints=1, error_kind="index"),
                ]
                state = profile(hist, stamp(2))["pd.select"]
                self.assertEqual((state["due_in"], state["stage"]), (1, 0))
                options, _ = candidates(session(), hist, stamp(3))
                self.assertEqual([c["skill"] for c in options], ["pd.select"])
                self.assertNotIn(options[0]["id"], state["seen"])
                unseen_levels = [
                    t["level"]
                    for t in TASKS.values()
                    if t["skill"] == "pd.select" and t["id"] not in state["seen"]
                ]
                self.assertEqual(options[0]["level"], min(unseen_levels))
                self.assertEqual(options[0]["error_kind"], "index")
                self.assertEqual(
                    memory(hist, stamp(3))[-1],
                    {
                        "skill": "pd.select",
                        "task_id": "pd-review-queue",
                        "days_ago": 1,
                        "outcome": outcome,
                        "error_kind": "index",
                        "hints": 1,
                    },
                )

    def test_alternate_reviews_with_new_skills_within_selected_track(self):
        hist = [
            attempt("pd-paid-cities", outcome="assisted"),
            attempt("pd-category-revenue", outcome="assisted"),
        ]
        lesson = session(track="pd")
        options, _ = candidates(lesson, hist, stamp(1))
        self.assertEqual({t["skill"] for t in options}, {"pd.select", "pd.groupby"})
        hist.append(attempt(options[0]["id"], 1, session_id=2))
        following, _ = candidates(lesson, hist, stamp(1))
        self.assertTrue(following)
        self.assertTrue(
            all(t["skill"].startswith("pd.") and t["due_in"] is None for t in following)
        )
        self.assertFalse({t["id"] for t in following} & {a["task_id"] for a in hist})

    def test_interview_prefers_unseen_prompts_and_labels_repeats(self):
        hist = [attempt("pd-paid-cities", outcome="shown")]
        options, _ = candidates(session(mode="interview"), hist, stamp(2))
        self.assertTrue(options)
        self.assertTrue(all(t["new"] and t["id"] != "pd-paid-cities" for t in options))
        hist = [attempt(key) for key in TASKS]
        options, _ = candidates(session(mode="interview"), hist, stamp(2))
        self.assertTrue(options)
        self.assertFalse(any(t["new"] for t in options))

    def test_no_task_exceeds_remaining_time_and_case_is_standalone(self):
        options, _ = candidates(session(minutes=1), [], stamp())
        self.assertEqual(options, [])
        options, _ = candidates(session(mode="case"), [], stamp())
        self.assertTrue(options)
        self.assertTrue(all(c["skill"].startswith("nlp.") for c in options))
        hist = [attempt(options[0]["id"], session_id=2)]
        self.assertEqual(candidates(session(mode="case"), hist, stamp())[0], [])
