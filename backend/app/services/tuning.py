"""在同一验证集上比较网格中的候选模型。"""

import math
from itertools import product
from time import perf_counter

from app.errors import AppError

MAX_TRIALS = 256


def candidates(item, spec, validate):
    grid = item.get("grid", {})
    if not isinstance(grid, dict) or set(grid) - spec["defaults"].keys():
        raise AppError(40001, "寻优字段不合法")
    if any(not isinstance(values, list) or not values for values in grid.values()):
        raise AppError(40001, "候选值必须是非空列表")
    count = math.prod(map(len, grid.values()))
    if count > MAX_TRIALS or (grid and count < 2):
        raise AppError(40001, f"参数寻优需要 2 至 {MAX_TRIALS} 组参数")
    for name, values in grid.items():
        if any(v in values[:i] for i, v in enumerate(values)):
            raise AppError(40001, f"{name} 的候选值重复")
        for value in values:
            validate(spec, {name: value})
    return [dict(zip(grid, values, strict=True)) for values in product(*grid.values())]


def search(ctx, item, metric, fit):
    trials = []
    winner = None
    best = None
    best_key = None
    algo = item["algo"]
    choices = item["choices"]
    for index, overrides in enumerate(choices, 1):
        ctx.check()
        params = {**item["params"], **overrides}
        stage = f"{algo} {index}/{len(choices)}"
        if best_key:
            stage += f" · 最佳 {metric} {best_key[0]:.4f}"
        ctx.set_stage(stage + " " + " ".join(f"{k}={v}" for k, v in overrides.items()))
        trial = {"index": index, "values": overrides}
        start = perf_counter()
        try:
            model, framework, fmt, metrics = fit(params)
            valid = metrics.get("valid", {})
            score = valid.get(metric)
            if overrides and (score is None or not math.isfinite(score)):
                raise ValueError(f"验证集无法计算 {metric}")
            auc = valid.get("auc")
            key = (score, auc if auc is not None and math.isfinite(auc) else -1)
            trial["metrics"] = metrics
            if best_key is None or key > best_key:
                best_key, best = key, index
                winner = model, framework, fmt, metrics, params
            del model
        except Exception as exc:
            trial["error"] = str(exc)[:500] or type(exc).__name__
        trial["seconds"] = round(perf_counter() - start, 3)
        trials.append(trial)
        ctx.advance(1)
    ctx.check()
    fixed = {k: v for k, v in item["params"].items() if k not in choices[0]}
    return winner, {"algo": algo, "metric": metric, "best": best, "fixed": fixed, "trials": trials}
