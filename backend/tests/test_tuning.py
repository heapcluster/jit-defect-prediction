"""[AI生成] 验证集网格搜索与固定参数兼容性。"""

from unittest.mock import Mock

import pytest
from app.errors import AppError
from app.services import train, tuning
from app.services.jobs import JobCancelled


def test_grid_and_fixed_share_validation():
    dt, lr = train._validate_algorithms([
        {"algo": "dt", "grid": {"max_depth": [2, 4], "min_samples_split": [2, 3]}},
        {"algo": "lr", "params": {"C": 2}},
    ])
    assert len(dt["choices"]) == 4
    assert dt["choices"][-1] == {"max_depth": 4, "min_samples_split": 3}
    assert lr["choices"] == [{}]
    assert lr["params"]["C"] == 2


@pytest.mark.parametrize("grid", [{"C": []}, {"C": [1, 1]}, {"C": list(range(257))},
                                  {"C": [1, "text"]}, {"bad": [1, 2]}])
def test_invalid_grid(grid):
    with pytest.raises(AppError):
        train._validate_algorithms([{"algo": "lr", "grid": grid}])


def test_validation_ties_and_failed_trial():
    ctx = Mock()
    item = train._validate_algorithms([{"algo": "lr", "grid": {"C": [1, 2, 3, 4]}}])[0]

    def fit(params):
        c = params["C"]
        if c == 2:
            raise ValueError("failed")
        return c, "sklearn", "pkl", {
            "train": {"recall": 1 / c},
            "valid": {"recall": 0.7, "auc": 0.6 if c == 1 else 0.8},
        }

    winner, report = tuning.search(ctx, item, "recall", fit)
    assert winner[0] == report["best"] == 3
    assert report["trials"][1]["error"] == "failed"
    assert ctx.advance.call_count == 4


def test_cancel_before_next_trial():
    ctx = Mock()
    ctx.check.side_effect = [None, JobCancelled()]
    fit = Mock(return_value=(1, "sklearn", "pkl", {"valid": {"f1": 0.2}}))
    item = train._validate_algorithms([{"algo": "lr", "grid": {"C": [1, 2]}}])[0]
    with pytest.raises(JobCancelled):
        tuning.search(ctx, item, "f1", fit)
    assert fit.call_count == 1
