"""预测性能评估：导入、预检、指标与图表、历史保存。"""

from __future__ import annotations

import shutil

import numpy as np
from sklearn.metrics import precision_recall_curve, roc_curve
from sqlalchemy import delete as sa_delete
from sqlalchemy import func, select

from app.constants import EVAL_METRICS, FIGURE_TYPES
from app.errors import AppError
from app.models import Dataset, Evaluation, EvaluationFigure, Prediction, User
from app.services import artifacts, datasets, uploads
from app.services.jobs import JobContext
from app.services.validation import label_int
from app.utils import iso, loads, new_id, now, valid_name
from data_model import charts, metrics as metric_lib


def import_file(user: User, filename: str, payload: bytes, label: str | None) -> dict:
    result = uploads.save_prediction_upload(user.user_id, filename, payload, label)
    return {
        "model_label": result["meta"].get("model_name"),
        "algorithm": result["meta"].get("algorithm"),
        "file_id": result["meta"]["file_id"],
        "label": result["meta"]["label"],
        "line": result["line"],
        "sample_count": result["sample_count"],
        "pos": result["pos"],
        "neg": result["neg"],
        "threshold": result["threshold"],
    }


def _dataset_predictions(db, dataset: Dataset) -> list[Prediction]:
    return db.scalars(
        select(Prediction).where(Prediction.dataset_id == dataset.dataset_id).order_by(Prediction.commit_hash)
    ).all()


def _threshold_of(rows: list[Prediction]) -> float | None:
    values = {round(float(row.threshold), 3) for row in rows}
    return values.pop() if len(values) == 1 else None


def precheck_dataset(db, user: User, dataset_id: str) -> dict:
    dataset = datasets.owned(db, user, dataset_id)
    if dataset.source_type != "prediction":
        raise AppError(40001, "仅接受预测结果数据集")
    rows = _dataset_predictions(db, dataset)
    if not rows:
        raise AppError(42201, "预测结果为空")
    invalid = [index + 1 for index, row in enumerate(rows) if row.actual_label is None]
    if invalid:
        raise AppError(42201, "预测结果缺少真实标签", {"invalid_rows": invalid[:20]})
    pos = sum(1 for row in rows if row.actual_label == 1)
    model_label = next((row.model_label or row.model_name for row in rows if row.model_label or row.model_name), None)
    return {
        "algorithm": datasets.prediction_algorithm(dataset),
        "line": dataset.line,
        "sample_count": len(rows),
        "pos": pos,
        "neg": len(rows) - pos,
        "model_label": model_label,
        "threshold": _threshold_of(rows),
    }


def _validate_request(metrics: list[str], threshold: float) -> None:
    if not metrics:
        raise AppError(40001, "至少选择一个指标")
    unknown = [item for item in metrics if item not in EVAL_METRICS]
    if unknown:
        raise AppError(40001, f"未知指标：{unknown[0]}")
    if len(set(metrics)) != len(metrics):
        raise AppError(40001, "指标不能重复")
    try:
        threshold = float(threshold)
    except (TypeError, ValueError):
        raise AppError(40001, "阈值非法")
    if not 0 <= threshold <= 1:
        raise AppError(40001, "阈值必须位于 0–1")


def planned_figures(metrics: list[str]) -> list[str]:
    figures = ["bar", "threshold", "distribution", "calibration"]
    if "auc" in metrics:
        figures.append("roc")
    if "ap" in metrics:
        figures.append("pr")
    if any(item in metrics for item in ("accuracy", "precision", "recall", "f1", "mcc")):
        figures.append("confusion")
    return figures


def _load_source(db, user: User, source: dict) -> dict:
    kind = source.get("kind")
    if kind == "dataset":
        dataset = datasets.owned(db, user, source.get("id", ""))
        if dataset.source_type != "prediction":
            raise AppError(40001, "仅接受预测结果数据集")
        rows = _dataset_predictions(db, dataset)
        if not rows:
            raise AppError(42201, "预测结果为空")
        if any(row.actual_label is None for row in rows):
            raise AppError(42201, "预测结果缺少真实标签")
        export_rows = [{"commit_hash": row.commit_hash, "contains_bug": row.actual_label,
                        "risk_score": row.risk_score} for row in rows]
        model_label = next((row.model_label or row.model_name for row in rows if row.model_label or row.model_name), None)
        return {
            "algorithm": datasets.prediction_algorithm(dataset), "rows": export_rows, "line": dataset.line,
            "model_name": next((row.model_name for row in rows if row.model_name), None),
            "model_label": model_label, "source_kind": "dataset",
            "source_label": dataset.name, "threshold": _threshold_of(rows),
            "source_id": dataset.dataset_id,
        }
    if kind == "file":
        meta, path = uploads.read_import(user.user_id, source.get("id", ""))
        if meta.get("role") != "data" or meta.get("page") != "evaluate":
            raise AppError(40401, "导入文件不存在")
        _, rows = artifacts.read_table(path)
        return {
            "rows": rows, "line": meta.get("line") or "expert",
            "model_name": None, "model_label": meta.get("model_name"), "algorithm": meta.get("algorithm"), "source_kind": "file",
            "source_label": meta.get("label") or meta.get("original_name") or "imported",
            "threshold": meta.get("threshold"), "source_id": None,
        }
    raise AppError(40001, "数据源类型非法")


def _labels_scores(rows: list[dict]) -> tuple[np.ndarray, np.ndarray]:
    labels, scores = [], []
    for index, row in enumerate(rows, start=1):
        label = label_int(row)
        if label is None:
            raise AppError(42201, "预测结果缺少真实标签")
        try:
            score = float(row.get("risk_score"))
        except (TypeError, ValueError):
            raise AppError(42201, "预测概率必须为 0–1 的有限数值", {"invalid_rows": [index]})
        if not np.isfinite(score) or not 0 <= score <= 1:
            raise AppError(42201, "预测概率必须为 0–1 的有限数值", {"invalid_rows": [index]})
        labels.append(label)
        scores.append(score)
    return np.array(labels, dtype=int), np.array(scores, dtype=float)


def _curves(y_true, y_score, metrics):
    def points(x, y):
        indices = np.linspace(0, len(x) - 1, min(len(x), 500), dtype=int)
        return np.column_stack((x[indices], y[indices])).round(6).tolist()

    curves = {}
    if "auc" in metrics:
        x, y, _ = roc_curve(y_true, y_score)
        curves["roc"] = points(x, y)
    if "ap" in metrics:
        y, x, _ = precision_recall_curve(y_true, y_score)
        curves["pr"] = points(x[::-1], y[::-1])
    x, *series = charts._threshold_data(y_true, y_score)
    for name, values in zip(("precision", "recall", "f1"), series):
        curves[name] = points(x, np.asarray(values))
    return curves


def _sample_labels(rows):
    labels = {str(row.get("commit_hash") or "").strip().lower(): label_int(row) for row in rows}
    return labels if "" not in labels and len(labels) == len(rows) else None


def _comparison_warning(reference, current):
    if reference is None or current is None:
        return "缺少唯一提交哈希，无法核对样本"
    if reference.keys() != current.keys():
        return "提交样本不同"
    if reference != current:
        return "同一提交的真实标签不一致"
    return ""


def _evaluate_one(ctx, source, metrics, threshold, fig_dir, prefix, stage):
    y_true, y_score = _labels_scores(source["rows"])
    if len(set(y_true.tolist())) < 2 and ("auc" in metrics or "ap" in metrics):
        raise AppError(42201, "单类别数据无法计算 AUC / AP")
    figures = planned_figures(metrics)
    fig_dir.mkdir(parents=True, exist_ok=True)
    paths: dict[str, str] = {}
    values = metric_lib.compute_metrics(y_true, y_score, threshold, metrics)
    for figure in figures:
        ctx.check()
        ctx.set_stage(f"{stage}生成 {figure} 图")
        target = fig_dir / f"{prefix}{figure}.png"
        if figure == "roc":
            charts.roc_figure(y_true, y_score, target)
        elif figure == "pr":
            charts.pr_figure(y_true, y_score, target)
        elif figure == "confusion":
            charts.confusion_figure(y_true, y_score, threshold, target)
        elif figure == "threshold":
            charts.threshold_figure(y_true, y_score, threshold, target)
        elif figure == "distribution":
            charts.distribution_figure(y_true, y_score, threshold, target)
        elif figure == "calibration":
            charts.calibration_figure(y_true, y_score, target)
        else:
            display = {name: values.get(name) for name in metrics}
            charts.bar_figure(display, target)
        paths[prefix + figure] = artifacts.rel(target)
        ctx.advance(1)
    pos = int((y_true == 1).sum())
    result = {
        "threshold": threshold,
        "sample_count": int(len(y_true)),
        "pos": pos,
        "neg": int(len(y_true)) - pos,
        "metrics": values,
        "figure_paths": paths,
        "metric_names": metrics,
    }
    result.update({key: source.get(key) for key in (
        "source_kind", "source_label", "model_name", "model_label", "algorithm", "line", "source_id"
    )})
    if prefix:
        result["curves"] = _curves(y_true, y_score, metrics)
        result["prefix"] = prefix
    return result


def run_evaluate(ctx: JobContext) -> None:
    from app.db import SessionLocal

    params = ctx.params
    metrics = list(params.get("metrics") or [])
    threshold = float(params.get("threshold", 0.5))
    _validate_request(metrics, threshold)
    sources = params.get("sources") or [params.get("source") or {}]
    multi = len(sources) > 1
    count = len(planned_figures(metrics))
    ctx.set_total(count * len(sources))
    out_dir = artifacts.output_dir(ctx.user_id, ctx.job_id)
    models, errors, paths = [], [], {}
    reference, warning = None, ""
    for i, spec in enumerate(sources, 1):
        ctx.check()
        stage = f"模型 {i}/{len(sources)} " if multi else ""
        ctx.set_stage(stage + "读取预测结果")
        name = (spec.get("display_name") or "").strip()
        try:
            with SessionLocal() as session:
                source = _load_source(session, session.get(User, ctx.user_id), spec)
            source["model_name"] = source["model_name"] or source["model_label"]
            source["model_label"] = (name or source["model_label"] or source["source_label"])[:128]
            result = _evaluate_one(ctx, source, metrics, threshold, out_dir / "figures",
                                   f"{i}_" if multi else "", stage)
        except AppError as exc:
            if not multi:
                raise
            errors.append({"name": name or f"模型 {i}", "message": exc.message})
            ctx.set_done(i * count)
            continue
        if multi:
            current = _sample_labels(source["rows"])
            if models:
                warning = warning or _comparison_warning(reference, current)
            else:
                reference = current
            paths.update(result.pop("figure_paths"))
        models.append(result)

    if not models:
        raise AppError(42201, "所有模型评估失败：" + errors[0]["message"])
    if multi:
        result = {
            "models": models, "errors": errors, "warning": warning, "threshold": threshold,
            "metric_names": metrics, "figure_paths": paths, "source_kind": "comparison",
            "source_label": f"{len(models)} 组预测结果", "model_label": f"{len(models)} 个模型",
            "sample_count": sum(item["sample_count"] for item in models),
            "pos": sum(item["pos"] for item in models), "neg": sum(item["neg"] for item in models),
        }
    path = out_dir / "evaluate.json"
    artifacts.write_json(path, result)
    ctx.set_output({"comparison_path": artifacts.rel(path)} if multi else result)


def _job_ref(db, user: User, job_id: str) -> dict:
    from app.models import Job

    job = db.get(Job, job_id)
    if job is None or job.owner_user_id != user.user_id:
        raise AppError(40401, "任务不存在")
    if job.kind != "evaluate" or job.status != "success":
        raise AppError(40901, "评估结果未就绪")
    ref = loads(job.output_ref_json, {}) or {}
    if ref.get("comparison_path"):
        path = artifacts.resolve(ref["comparison_path"])
        if not path.is_file():
            raise AppError(40901, "评估结果已失效")
        return artifacts.read_json(path)
    if not ref.get("metrics"):
        raise AppError(40901, "评估结果已失效")
    return ref


def _details(payload, keys, url):
    def figures(prefix):
        return [{"type": kind, "key": prefix + kind, "url": url + prefix + kind}
                for kind in FIGURE_TYPES if prefix + kind in keys]

    if payload.get("models"):
        return {
            "models": [{**item, "figures": figures(item["prefix"])} for item in payload["models"]],
            "warning": payload.get("warning"), "errors": payload.get("errors"), "figures": [],
            "metric_names": payload["metric_names"],
        }
    return {"figures": figures(""), "algorithm": payload.get("algorithm")}


def result_payload(ref: dict, job_id: str) -> dict:
    return {
        **_details(ref, ref.get("figure_paths") or {}, f"/api/evaluate/results/{job_id}/figures/"),
        "model_label": ref.get("model_label"),
        "threshold": ref.get("threshold"),
        "sample_count": ref.get("sample_count"),
        "pos": ref.get("pos"),
        "neg": ref.get("neg"),
        "metrics": ref.get("metrics") or {},
    }


def save_evaluation(db, user: User, job_id: str, name: str) -> str:
    if not valid_name(name):
        raise AppError(40001, "评估名称非法")
    ref = _job_ref(db, user, job_id)
    if db.scalar(select(Evaluation).where(Evaluation.owner_user_id == user.user_id, Evaluation.name == name)):
        raise AppError(40901, "评估名称已存在")
    evaluation_id = new_id("evaluation")
    target = artifacts.evaluation_dir(user.user_id, evaluation_id)
    copied: dict[str, dict] = {}
    for figure, path in (ref.get("figure_paths") or {}).items():
        source = artifacts.resolve(path)
        if not source.is_file():
            raise AppError(40901, "图表文件缺失")
        destination = target / "figures" / source.name
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, destination)
        copied[figure] = {
            "path": artifacts.rel(destination), "sha256": artifacts.file_sha256(destination),
        }
    evaluation = Evaluation(
        evaluation_id=evaluation_id,
        owner_user_id=user.user_id,
        name=name,
        source_kind=ref.get("source_kind") or "file",
        source_label=str(ref.get("source_label") or "")[:255],
        dataset_id=ref.get("source_id") if ref.get("source_kind") == "dataset" else None,
        model_name=None,  # 历史使用名称快照，原模型可独立删除
        model_label=ref.get("model_label"),
        threshold=float(ref.get("threshold", 0.5)),
        metrics_json={
            **{key: ref[key] for key in ("models", "warning", "errors", "algorithm") if key in ref},
            "metrics": ref.get("metrics") or {},
            "metric_names": ref.get("metric_names") or list((ref.get("metrics") or {}).keys()),
            "sample_count": ref.get("sample_count"),
            "pos": ref.get("pos"),
            "neg": ref.get("neg"),
        },
        sample_count=int(ref.get("sample_count") or 0),
        pos_count=int(ref.get("pos") or 0),
        neg_count=int(ref.get("neg") or 0),
        created_at=now(),
    )
    try:
        db.add(evaluation)
        db.flush()
        for figure, item in copied.items():
            db.add(EvaluationFigure(
                figure_id=new_id("figure"), evaluation_id=evaluation_id, figure_type=figure,
                file_path=item["path"], sha256=item["sha256"], created_at=now(),
            ))
        db.commit()
    except Exception:
        db.rollback()
        raise
    return evaluation_id


def history(db, user: User, q: str | None, page: int, page_size: int) -> dict:
    query = select(Evaluation).where(Evaluation.owner_user_id == user.user_id)
    count_query = select(func.count()).select_from(Evaluation).where(Evaluation.owner_user_id == user.user_id)
    if q:
        query = query.where(Evaluation.name.like(f"%{q}%"))
        count_query = count_query.where(Evaluation.name.like(f"%{q}%"))
    total = db.scalar(count_query) or 0
    rows = db.scalars(
        query.order_by(Evaluation.created_at.desc(), Evaluation.evaluation_id.asc())
        .offset(page_size * (page - 1)).limit(page_size)
    ).all()
    items = []
    for row in rows:
        payload = row.metrics_json or {}
        items.append({
            "evaluation_id": row.evaluation_id, "name": row.name, "source_kind": row.source_kind,
            "source_label": row.source_label, "model_label": row.model_label,
            "threshold": float(row.threshold), "sample_count": row.sample_count,
            "metrics": payload.get("metrics") or {}, "created_at": iso(row.created_at),
        })
    return {"items": items, "total": total, "page": page, "page_size": page_size}


def _owned_evaluation(db, user: User, evaluation_id: str) -> Evaluation:
    row = db.get(Evaluation, evaluation_id)
    if row is None or row.owner_user_id != user.user_id:
        raise AppError(40401, "评估记录不存在")
    return row


def evaluation_detail(db, user: User, evaluation_id: str) -> dict:
    row = _owned_evaluation(db, user, evaluation_id)
    payload = row.metrics_json or {}
    figures = db.scalars(
        select(EvaluationFigure).where(EvaluationFigure.evaluation_id == evaluation_id)
    ).all()
    return {
        "evaluation_id": row.evaluation_id,
        "name": row.name,
        "source_kind": row.source_kind,
        "source_label": row.source_label,
        "model_label": row.model_label,
        "threshold": float(row.threshold),
        "sample_count": row.sample_count,
        "pos": row.pos_count,
        "neg": row.neg_count,
        "metrics": payload.get("metrics") or {},
        "created_at": iso(row.created_at),
        **_details(payload, {item.figure_type for item in figures},
                   f"/api/evaluate/history/{evaluation_id}/figures/"),
    }


def evaluation_figure_path(db, user: User, evaluation_id: str, figure_type: str) -> str:
    row = _owned_evaluation(db, user, evaluation_id)
    figure = db.scalar(
        select(EvaluationFigure).where(
            EvaluationFigure.evaluation_id == row.evaluation_id, EvaluationFigure.figure_type == figure_type
        )
    )
    if figure is None:
        raise AppError(40901, "图表不存在")
    path = artifacts.resolve(figure.file_path)
    if not path.is_file():
        raise AppError(40901, "图表文件缺失")
    return figure.file_path


def delete_evaluation(db, user: User, evaluation_id: str) -> None:
    row = _owned_evaluation(db, user, evaluation_id)
    user_id = row.owner_user_id
    try:
        db.execute(sa_delete(EvaluationFigure).where(EvaluationFigure.evaluation_id == evaluation_id))
        db.delete(row)
        db.commit()
    except Exception:
        db.rollback()
        raise
    shutil.rmtree(artifacts.evaluation_dir(user_id, evaluation_id), ignore_errors=True)


def export_table(ref: dict) -> tuple[list[str], list[dict]]:
    metrics = ref.get("metrics") or {}
    names = ref.get("metric_names") or list(metrics.keys())
    if ref.get("models"):
        columns = ["model_name", "algorithm", "source", "sample_count", "pos", "neg", *names, "threshold", "warning"]
        return columns, [{
            "model_name": item["model_label"], "algorithm": item.get("algorithm") or "",
            "source": item["source_label"], "sample_count": item["sample_count"],
            "pos": item["pos"], "neg": item["neg"], **item["metrics"],
            "threshold": ref["threshold"], "warning": ref.get("warning") or "",
        } for item in ref["models"]]
    columns = list(names) + ["threshold"]
    row = {name: metrics.get(name) for name in names}
    row["threshold"] = ref.get("threshold")
    return columns, [row]
