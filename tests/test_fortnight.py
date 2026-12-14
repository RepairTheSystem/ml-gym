"""Exercise the 35-minute fallback with and without regular hints."""
from datetime import datetime, timedelta
import unittest

from gymapp.planner import candidates


class Fortnight(unittest.TestCase):
    def test_two_weeks_with_a_weekly_case(self):
        for cadence in (0, 3):
            with self.subTest(every_nth_assisted=cadence):
                history = []
                for i in range(14):
                    at = int((datetime(2026, 2, 2, 12) + timedelta(days=i)).timestamp())
                    weekly = i % 7 == 6
                    session = dict(
                        id=i + 1, mode="case" if weekly else "practice", minutes=35, track=""
                    )
                    batch = []
                    while choices := candidates(session, history, at)[0]:
                        task = choices[0]
                        aided = cadence > 0 and len(history) % cadence == 0
                        batch.append(task)
                        history.append(
                            dict(
                                session_id=i + 1,
                                task_id=task["id"],
                                started=at,
                                finished=at,
                                outcome="assisted" if aided else "solo",
                                hints=int(aided),
                                error_kind="shape" if aided else "",
                            )
                        )
                    self.assertEqual(len(batch), len(set(t["id"] for t in batch)))
                    self.assertTrue(30 <= sum(t["minutes"] for t in batch) <= 35)
                    self.assertEqual(weekly, len(batch) == 1)
                    self.assertTrue(all(t["skill"].startswith("nlp.") == weekly for t in batch))
                self.assertGreaterEqual(len(set(a["task_id"] for a in history)), 50)
