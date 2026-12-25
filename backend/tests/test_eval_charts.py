"""纯图表测试；用 unittest 独立加载，避免 pytest conftest 的数据库 fixture。"""

from __future__ import annotations

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import numpy as np
from PIL import Image

from data_model import charts


class EvalChartsTests(unittest.TestCase):
    def test_threshold_values_and_inclusive_endpoints(self):
        thresholds, precision, recall, f1 = charts._threshold_data(
            [0, 1, 1, 0], [0.0, 0.5, 1.0, 0.5]
        )
        np.testing.assert_array_equal(thresholds, np.arange(101) / 100.0)
        np.testing.assert_allclose(np.diff(thresholds), 0.01)
        np.testing.assert_allclose(precision, np.r_[0.5, np.full(50, 2 / 3), np.ones(50)])
        np.testing.assert_allclose(recall, np.r_[np.ones(51), np.full(50, 0.5)])
        np.testing.assert_allclose(f1, np.r_[2 / 3, np.full(50, 0.8), np.full(50, 2 / 3)])

    def test_threshold_decimal_grid_equality(self):
        _, precision, recall, f1 = charts._threshold_data([1, 1, 1], [0.29, 0.57, 0.58])
        np.testing.assert_allclose(precision[[29, 57, 58]], [1, 1, 1])
        np.testing.assert_allclose(recall[[29, 57, 58]], [1, 2 / 3, 1 / 3])
        np.testing.assert_allclose(f1[[29, 57, 58]], [1, 0.8, 0.5])

    def test_threshold_zero_division_and_constant_scores(self):
        for score in (0.0, 0.5, 1.0):
            for labels in ([0, 0], [1, 1], [0, 1]):
                with self.subTest(score=score, labels=labels):
                    thresholds, precision, recall, f1 = charts._threshold_data(labels, [score, score])
                    active = thresholds <= score
                    prevalence = sum(labels) / len(labels)
                    expected_precision = np.where(active, prevalence, 0.0)
                    expected_recall = np.where(active & (prevalence > 0), 1.0, 0.0)
                    expected_f1 = np.where(active, 2 * prevalence / (1 + prevalence), 0.0)
                    np.testing.assert_allclose(precision, expected_precision)
                    np.testing.assert_allclose(recall, expected_recall)
                    np.testing.assert_allclose(f1, expected_f1)

    @staticmethod
    def _bin_sample():
        # 包含全部边界（特别是 0、0.3、0.6、0.7、1）及箱内样本。
        scores = np.array([0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1, 0.05, 0.15, 0.95])
        labels = np.array([0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 1, 1, 0, 0])
        return labels, scores

    def test_distribution_exact_bins_and_class_counts(self):
        labels, scores = self._bin_sample()
        edges, normal, defect = charts._distribution_data(labels, scores)
        np.testing.assert_array_equal(edges, [0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1])
        np.testing.assert_allclose(np.diff(edges), 0.1)
        np.testing.assert_array_equal(normal, [1, 1, 1, 0, 1, 0, 1, 0, 1, 1])
        np.testing.assert_array_equal(defect, [1, 1, 0, 1, 0, 1, 0, 1, 0, 2])
        self.assertEqual(int(normal.sum() + defect.sum()), len(scores))

    def test_calibration_exact_bins_and_empty_bin_removal(self):
        labels, scores = self._bin_sample()
        mean_score, positive_fraction = charts._calibration_data(labels, scores)
        np.testing.assert_allclose(mean_score, [0.025, 0.125, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.95])
        np.testing.assert_allclose(positive_fraction, [0.5, 0.5, 0, 1, 0, 1, 0, 1, 0, 2 / 3])
        mean_score, positive_fraction = charts._calibration_data(
            [0, 1, 1, 1, 0, 1], [0, 0.02, 0.15, 0.19, 0.91, 1]
        )
        np.testing.assert_allclose(mean_score, [0.01, 0.17, 0.955])
        np.testing.assert_allclose(positive_fraction, [0.5, 1, 0.5])
        self.assertEqual(len(mean_score), 3)

    def test_single_class_and_constant_score_bin_values(self):
        for label in (0, 1):
            for score, bin_index in ((0.0, 0), (0.5, 5), (1.0, 9)):
                with self.subTest(label=label, score=score):
                    _, normal, defect = charts._distribution_data([label] * 3, [score] * 3)
                    expected = np.zeros(10, dtype=int)
                    expected[bin_index] = 3
                    np.testing.assert_array_equal(normal, expected if label == 0 else np.zeros(10))
                    np.testing.assert_array_equal(defect, expected if label == 1 else np.zeros(10))
                    mean_score, positive_fraction = charts._calibration_data([label] * 3, [score] * 3)
                    np.testing.assert_allclose(mean_score, [score])
                    np.testing.assert_allclose(positive_fraction, [label])

    def test_data_helpers_do_not_mutate_inputs(self):
        labels, scores = self._bin_sample()
        original_labels, original_scores = labels.copy(), scores.copy()
        labels.setflags(write=False)
        scores.setflags(write=False)
        for calculate in (charts._threshold_data, charts._distribution_data, charts._calibration_data):
            calculate(labels, scores)
            np.testing.assert_array_equal(labels, original_labels)
            np.testing.assert_array_equal(scores, original_scores)

    def _capture_axes(self, renderer, *args):
        # 拦截保存以直接检查曲线、箱计数和注释；PNG 流程另行实测。
        with patch.object(charts, "_save", return_value=(500, 400)) as save:
            renderer(*args, Path(__file__).with_name("unused-chart.png"))
        fig = save.call_args.args[0]
        self.addCleanup(charts.plt.close, fig)
        return fig.axes[0]

    def test_threshold_plot_curves_and_boundary_markers(self):
        for threshold in (0.0, 1.0):
            with self.subTest(threshold=threshold):
                ax = self._capture_axes(charts.threshold_figure, [0, 1], [0, 1], threshold)
                self.assertEqual([line.get_label() for line in ax.lines[:3]], ["Precision", "Recall", "F1"])
                self.assertEqual(len(ax.lines), 4)
                for line in ax.lines[:3]:
                    np.testing.assert_array_equal(line.get_xdata(), np.arange(101) / 100.0)
                marker = ax.lines[-1]
                np.testing.assert_array_equal(marker.get_xdata(), [threshold, threshold])
                self.assertEqual(marker.get_linestyle(), "--")
                self.assertIn(f"{threshold:.2f}", marker.get_label())

    def test_distribution_plot_counts_and_boundary_markers(self):
        labels, scores = self._bin_sample()
        for threshold in (0.0, 1.0):
            with self.subTest(threshold=threshold):
                ax = self._capture_axes(charts.distribution_figure, labels, scores, threshold)
                self.assertEqual(len(ax.patches), 20)
                np.testing.assert_allclose([bar.get_width() for bar in ax.patches], 0.1)
                np.testing.assert_array_equal(
                    [bar.get_height() for bar in ax.patches],
                    [1, 1, 1, 0, 1, 0, 1, 0, 1, 1, 1, 1, 0, 1, 0, 1, 0, 1, 0, 2],
                )
                np.testing.assert_array_equal(ax.lines[0].get_xdata(), [threshold, threshold])
                self.assertEqual(ax.lines[0].get_linestyle(), "--")
                self.assertIn(f"{threshold:.2f}", ax.lines[0].get_label())

    def test_calibration_plot_values_ideal_line_and_caution(self):
        ax = self._capture_axes(charts.calibration_figure, [0, 1, 1], [0, 0.04, 1])
        self.assertEqual(len(ax.lines), 2)
        ideal, observed = ax.lines
        np.testing.assert_array_equal(ideal.get_xdata(), [0, 1])
        np.testing.assert_array_equal(ideal.get_ydata(), [0, 1])
        self.assertEqual(ideal.get_linestyle(), "--")
        np.testing.assert_allclose(observed.get_xdata(), [0.02, 1])
        np.testing.assert_allclose(observed.get_ydata(), [0.5, 1])
        self.assertEqual(observed.get_marker(), "o")
        self.assertIn("reference only", ax.get_title().lower())
        self.assertIn("small samples", ax.get_title().lower())
        self.assertIn("reference only", observed.get_label().lower())
        self.assertIsNotNone(ax.get_legend())

    def _assert_png(self, renderer, path, *args):
        figures_before = charts.plt.get_fignums()
        result = renderer(*args, path)
        self.assertEqual(len(result), 2)
        self.assertTrue(all(isinstance(value, int) and value > 0 for value in result))
        with Image.open(path) as image:
            self.assertEqual(image.format, "PNG")
            self.assertEqual(image.size, (600, 480))
            image.load()
        self.assertEqual(charts.plt.get_fignums(), figures_before)

    def test_three_pngs_with_mixed_labels_and_nonconstant_scores(self):
        labels, scores = self._bin_sample()
        labels_before, scores_before = labels.copy(), scores.copy()
        with TemporaryDirectory(prefix="eval-charts-") as directory:
            root = Path(directory)
            self._assert_png(charts.threshold_figure, root / "nested" / "threshold.png", labels, scores, 0.37)
            self._assert_png(charts.distribution_figure, root / "distribution.png", labels, scores, 0.37)
            self._assert_png(charts.calibration_figure, root / "calibration.png", labels, scores)
        np.testing.assert_array_equal(labels, labels_before)
        np.testing.assert_array_equal(scores, scores_before)

    def test_three_pngs_for_single_classes_constant_scores_and_threshold_edges(self):
        with TemporaryDirectory(prefix="eval-charts-edge-") as directory:
            root = Path(directory)
            for labels in ([0, 0], [1, 1], [0, 1]):
                for score in (0.0, 0.5, 1.0):
                    for threshold in (0.0, 1.0):
                        with self.subTest(labels=labels, score=score, threshold=threshold):
                            scores = [score, score]
                            self._assert_png(charts.threshold_figure, root / "threshold.png", labels, scores, threshold)
                            self._assert_png(charts.distribution_figure, root / "distribution.png", labels, scores, threshold)
                            self._assert_png(charts.calibration_figure, root / "calibration.png", labels, scores)


if __name__ == "__main__":
    unittest.main()
