"""Сравнение данных графика с учётом допустимых вариантов оформления."""

import unittest

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from exercises.figures import TASKS, check_figure


CATALOGUE = {task["id"]: task for task in TASKS}


def draw(task_id, index=0):
    task = CATALOGUE[task_id]
    env = {}
    exec(task["setup"], env)
    exec(task["solution"], env)
    return env["solve"](*eval(task["cases"][index], env))


class FigureTests(unittest.TestCase):
    def tearDown(self):
        plt.close("all")

    def test_all_cases_generate_comparable_figures(self):
        self.assertEqual(len(CATALOGUE), len(TASKS))
        for task in TASKS:
            self.assertTrue(task["plot"])
            for i in range(len(task["cases"])):
                with self.subTest(task=task["id"], case=i):
                    actual = draw(task["id"], i)
                    actual.set_size_inches(5, 4)
                    check_figure(actual, draw(task["id"], i))
                    plt.close("all")

    def test_alternative_plot_layout_and_colors(self):
        target = draw("plt-latency")
        actual, (a, b) = plt.subplots(1, 2)
        a.plot([1, 2, 4], [90, 120, 100], "r--")
        b.plot([1, 2, 4], [48, 60, 30], "g:")
        a.set(xlabel="День", ylabel="Задержка, мс")
        b.set(xlabel="День", ylabel="Токены")
        check_figure(actual, target)
        b.lines[0].set_ydata([60, 48, 30])
        with self.assertRaisesRegex(AssertionError, "График 2"):
            check_figure(actual, target)

    def test_missing_panel_wrong_label_or_log_axis(self):
        target = draw("plt-learning")
        with self.assertRaisesRegex(AssertionError, "Figure"):
            check_figure(target.axes[0], target)
        with self.assertRaisesRegex(AssertionError, "подграфиков"):
            check_figure(plt.figure(), target)
        actual = draw("plt-learning")
        ax = actual.axes[0]
        ax.set_ylabel("Потери")
        with self.assertRaisesRegex(AssertionError, "Train loss"):
            check_figure(actual, target)
        ax.set(ylabel="Train loss", yscale="log")
        with self.assertRaisesRegex(AssertionError, "шкалу"):
            check_figure(actual, target)

    def test_histogram_exact_edges_and_frequencies(self):
        target = draw("sns-length")
        actual, ax = plt.subplots()
        ax.hist([0, 1, 2, 4, 6], bins=[0, 2, 4, 6])
        ax.set(xlabel="Токены", ylabel="Ответы")
        check_figure(actual, target)
        ax.patches[0].set_width(1.9)
        with self.assertRaisesRegex(AssertionError, "Границы"):
            check_figure(actual, target)
        latency = draw("sns-latency", 1)
        bars = latency.axes[0].patches
        np.testing.assert_allclose([p.get_height() for p in bars], [0.25, 0.25, 0, 0.5])
        bars[0].set_height(1)
        with self.assertRaisesRegex(AssertionError, "нормировку"):
            check_figure(latency, draw("sns-latency", 1))

    def test_category_order_independent_of_bar_width(self):
        target = draw("sns-decision")
        actual, ax = plt.subplots()
        ax.bar(["keep", "edit", "reject"], [0.75, 0, 0.25], width=0.45)
        ax.set(xlabel="Решение", ylabel="Доля")
        check_figure(actual, target)
        ax.set_xticks([0, 1, 2], ["keep", "reject", "edit"])
        with self.assertRaisesRegex(AssertionError, "порядок"):
            check_figure(actual, target)
        intent = draw("sns-intent")
        intent.axes[0].patches[1].set_height(1 / 3)
        with self.assertRaisesRegex(AssertionError, "знаменатель"):
            check_figure(intent, draw("sns-intent"))

    def test_heatmap_accepts_imshow_without_colorbar_but_rejects_transpose(self):
        target = draw("sns-confusion")
        actual, ax = plt.subplots()
        image = ax.imshow([[2, 1], [0, 1]])
        ax.set_xticks([0, 1], ["ok", "error"])
        ax.set_yticks([0, 1], ["ok", "error"])
        ax.set(xlabel="Прогноз", ylabel="Истина")
        check_figure(actual, target)
        image.set_data([[2, 0], [1, 1]])
        with self.assertRaisesRegex(AssertionError, "ячее"):
            check_figure(actual, target)

    def test_missing_score_is_not_zero_and_scale_is_fixed(self):
        target = draw("sns-scores")
        actual = draw("sns-scores")
        mesh = actual.axes[0].collections[0]
        mesh.set_clim(0, 0.75)
        with self.assertRaisesRegex(AssertionError, "цветовая"):
            check_figure(actual, target)
        mesh.set_clim(0, 1)
        mesh.set_array(np.asarray([[0.5, 0.0], [0.0, 0.75]]))
        with self.assertRaisesRegex(AssertionError, "Пропуски"):
            check_figure(actual, target)

    def test_retrieval_denominator_includes_queries_without_hits(self):
        hits, mrr = draw("plt-ranking").axes
        np.testing.assert_allclose(hits.lines[0].get_xydata(), [[1, 0.25], [2, 0.5], [4, 0.75]])
        np.testing.assert_allclose(mrr.lines[0].get_ydata(), [0.25, 0.375, 0.4375])

    def test_token_weights_and_claim_totals(self):
        volume = draw("sns-volume").axes[0]
        np.testing.assert_allclose([p.get_height() for p in volume.patches], [5, 20])
        claims = draw("sns-grounded").axes[0]
        np.testing.assert_allclose([p.get_height() for p in claims.patches], [0.6, 1])

    def test_heatmaps_keep_asymmetric_dimensions_and_dialog_boundaries(self):
        for task, index, expected in [
            ("sns-transitions", 0, [[0.5, 0.5], [1, 0]]),
            ("sns-transitions", 2, [[0, 0], [0, 0]]),
            ("sns-attention", 1, [[0.4, 1 / 3, 4 / 15]]),
            ("sns-overlap", 1, [[0, 1, 0.5], [0, 0, 0]]),
        ]:
            with self.subTest(task=task, index=index):
                mesh = draw(task, index).axes[0].collections[0]
                np.testing.assert_allclose(mesh.get_array().reshape(np.shape(expected)), expected)
                self.assertEqual(mesh.get_clim(), (0, 1))
