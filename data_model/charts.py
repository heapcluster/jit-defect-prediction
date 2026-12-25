"""评估图表：后端生成 PNG。"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from sklearn.metrics import (  # noqa: E402
    ConfusionMatrixDisplay,
    auc,
    precision_recall_curve,
    precision_recall_fscore_support,
    roc_curve,
)

from data_model import metrics as metric_lib  # noqa: E402


def _save(fig, path: Path) -> tuple[int, int]:
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(path, dpi=120)
    size = fig.get_size_inches() * fig.dpi
    plt.close(fig)
    return int(size[0]), int(size[1])


def roc_figure(y_true, y_score, path: Path) -> tuple[int, int]:
    fpr, tpr, _ = roc_curve(y_true, y_score)
    fig, ax = plt.subplots(figsize=(5, 4))
    ax.plot(fpr, tpr, color="#2f6fed", label=f"AUC={auc(fpr, tpr):.3f}")
    ax.plot([0, 1], [0, 1], linestyle="--", color="#9aa4b2")
    ax.set_xlabel("False Positive Rate")
    ax.set_ylabel("True Positive Rate")
    ax.set_title("ROC Curve")
    ax.legend(loc="lower right")
    return _save(fig, path)


def pr_figure(y_true, y_score, path: Path) -> tuple[int, int]:
    precision, recall, _ = precision_recall_curve(y_true, y_score)
    fig, ax = plt.subplots(figsize=(5, 4))
    ax.plot(recall, precision, color="#e07b39")
    ax.set_xlabel("Recall")
    ax.set_ylabel("Precision")
    ax.set_title("Precision-Recall Curve")
    return _save(fig, path)


def confusion_figure(y_true, y_score, threshold: float, path: Path) -> tuple[int, int]:
    tn, fp, fn, tp = metric_lib.confusion(y_true, y_score, threshold)
    fig, ax = plt.subplots(figsize=(4, 4))
    matrix = np.array([[tn, fp], [fn, tp]])
    disp = ConfusionMatrixDisplay(matrix, display_labels=["normal", "defect"])
    disp.plot(ax=ax, colorbar=False, cmap="Blues")
    ax.set_title(f"Confusion Matrix @ {threshold:.2f}")
    return _save(fig, path)


def bar_figure(metrics: dict, path: Path) -> tuple[int, int]:
    labels = [key.upper() for key, value in metrics.items() if value is not None]
    values = [float(value) for value in metrics.values() if value is not None]
    fig, ax = plt.subplots(figsize=(6, 4))
    ax.bar(labels, values, color="#2f6fed")
    for index, value in enumerate(values):
        ax.text(index, value, f"{value:.3f}", ha="center", va="bottom", fontsize=8)
    ax.set_ylim(0, 1.05)
    ax.set_title("Selected Metrics")
    return _save(fig, path)


def _threshold_data(y_true, y_score):
    """扫描包含两端的 101 个阈值，不修改输入标签或分数。"""
    y_true = np.asarray(y_true, dtype=int)
    y_score = np.asarray(y_score, dtype=float)
    thresholds = np.arange(101, dtype=float) / 100.0
    values = []
    for threshold in thresholds:
        predicted = (y_score >= threshold).astype(int)
        precision, recall, f1, _ = precision_recall_fscore_support(
            y_true, predicted, average="binary", zero_division=0
        )
        values.append((precision, recall, f1))
    precision, recall, f1 = np.asarray(values).T
    return thresholds, precision, recall, f1


def threshold_figure(y_true, y_score, threshold: float, path: Path) -> tuple[int, int]:
    thresholds, precision, recall, f1 = _threshold_data(y_true, y_score)
    fig, ax = plt.subplots(figsize=(5, 4))
    ax.plot(thresholds, precision, color="#2f6fed", label="Precision")
    ax.plot(thresholds, recall, color="#e07b39", label="Recall")
    ax.plot(thresholds, f1, color="#399b75", label="F1")
    ax.axvline(threshold, linestyle="--", color="#9aa4b2", label=f"Threshold={threshold:.2f}")
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1.05)
    ax.set_xlabel("Threshold")
    ax.set_ylabel("Metric Value")
    ax.set_title("Precision / Recall / F1 by Threshold")
    ax.legend()
    return _save(fig, path)


def _distribution_data(y_true, y_score):
    """固定十个等宽箱，左闭右开，最后一箱包含概率 1。"""
    y_true = np.asarray(y_true, dtype=int)
    y_score = np.asarray(y_score, dtype=float)
    edges = np.arange(11, dtype=float) / 10.0
    normal, _ = np.histogram(y_score[y_true == 0], bins=edges)
    defect, _ = np.histogram(y_score[y_true == 1], bins=edges)
    return edges, normal, defect


def distribution_figure(y_true, y_score, threshold: float, path: Path) -> tuple[int, int]:
    edges, normal, defect = _distribution_data(y_true, y_score)
    fig, ax = plt.subplots(figsize=(5, 4))
    ax.bar(
        edges[:-1], normal, width=np.diff(edges), align="edge",
        color="#2f6fed", alpha=0.55, label="True normal (0)",
    )
    ax.bar(
        edges[:-1], defect, width=np.diff(edges), align="edge",
        color="#e07b39", alpha=0.55, label="True defect (1)",
    )
    ax.axvline(threshold, linestyle="--", color="#9aa4b2", label=f"Threshold={threshold:.2f}")
    ax.set_xlim(0, 1)
    ax.set_xlabel("Predicted Probability")
    ax.set_ylabel("Sample Count")
    ax.set_title("Score Distribution by True Label")
    ax.legend()
    return _save(fig, path)


def _calibration_data(y_true, y_score):
    """按固定十箱计算非空箱的均值概率与真实正类比例。"""
    y_true = np.asarray(y_true, dtype=int)
    y_score = np.asarray(y_score, dtype=float)
    edges = np.arange(11, dtype=float) / 10.0
    counts, _ = np.histogram(y_score, bins=edges)
    score_sums, _ = np.histogram(y_score, bins=edges, weights=y_score)
    positive_counts, _ = np.histogram(y_score, bins=edges, weights=(y_true == 1).astype(int))
    occupied = counts > 0
    return score_sums[occupied] / counts[occupied], positive_counts[occupied] / counts[occupied]


def calibration_figure(y_true, y_score, path: Path) -> tuple[int, int]:
    mean_score, positive_fraction = _calibration_data(y_true, y_score)
    fig, ax = plt.subplots(figsize=(5, 4))
    ax.plot([0, 1], [0, 1], linestyle="--", color="#9aa4b2", label="Ideal (y = x)")
    ax.plot(
        mean_score, positive_fraction, marker="o", color="#2f6fed",
        label="Observed (small samples: reference only)",
    )
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1.05)
    ax.set_xlabel("Mean Predicted Probability")
    ax.set_ylabel("Observed Positive Fraction")
    ax.set_title("Calibration Curve\nSmall samples: reference only")
    ax.legend()
    return _save(fig, path)
