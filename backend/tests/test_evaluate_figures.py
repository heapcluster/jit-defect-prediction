from __future__ import annotations

import io
from concurrent.futures import Future

import pytest
from PIL import Image

from app.constants import EXPERT_COLUMNS, SEMANTIC_COLUMNS
from app.errors import AppError
from app.services import artifacts, evaluate, jobs
from tests.helpers import expert_rows


@pytest.mark.parametrize('metrics,expected', [
    (['accuracy'], {'bar', 'confusion', 'threshold', 'distribution', 'calibration'}),
    (['auc', 'ap'], {'bar', 'roc', 'pr', 'threshold', 'distribution', 'calibration'}),
])
def test_planned_figures(metrics, expected):
    assert set(evaluate.planned_figures(metrics)) == expected


@pytest.mark.parametrize('score', [None, '', 'nan', float('inf'), -0.1, 1.1])
def test_invalid_probability_rejected(score):
    with pytest.raises(AppError) as exc:
        evaluate._labels_scores([{'contains_bug': True, 'risk_score': score}])
    assert exc.value.code == 42201


@pytest.mark.parametrize('line,threshold', [('expert', 0.0), ('semantic', 1.0)])
def test_single_class_file_figures_and_history(user_client, monkeypatch, line, threshold):
    def submit(fn, *args, **kwargs):
        future = Future()
        try:
            future.set_result(fn(*args, **kwargs))
        except Exception as exc:
            future.set_exception(exc)
        return future

    monkeypatch.setattr(jobs.manager._executor, 'submit', submit)
    rows = expert_rows(4, positive=False)
    columns = EXPERT_COLUMNS
    if line == 'semantic':
        columns = SEMANTIC_COLUMNS
        for row in rows:
            row.update({name: 0.1 for name in columns if name.startswith('f_')})
    for row in rows:
        row.update(risk_score=threshold, predicted_label=1, threshold=threshold)
    imported = user_client.post('/api/evaluate/import', files={
        'file': ('predictions.csv', artifacts.table_bytes(columns + ['risk_score', 'predicted_label', 'threshold'], rows, 'csv'), 'text/csv')
    })
    assert imported.status_code == 200, imported.text
    response = user_client.post('/api/evaluate/run', json={
        'source': {'kind': 'file', 'id': imported.json()['data']['file_id']},
        'metrics': ['accuracy'], 'threshold': threshold,
    })
    assert response.status_code == 202, response.text
    job_id = response.json()['data']['job_id']
    assert response.json()['data']['total_figures'] == 5
    job = user_client.get(f'/api/jobs/{job_id}').json()['data']
    assert job['status'] == 'success', job
    result = user_client.get(f'/api/evaluate/results/{job_id}').json()['data']
    assert set(result['metrics']) == {'accuracy'}
    assert result['threshold'] == threshold
    types = {'bar', 'confusion', 'threshold', 'distribution', 'calibration'}
    assert {fig['type'] for fig in result['figures']} == types
    for fig in result['figures']:
        image = user_client.get(fig['url'])
        assert image.status_code == 200
        with Image.open(io.BytesIO(image.content)) as png:
            assert png.format == 'PNG'
            png.load()
    saved = user_client.post('/api/evaluate/save', json={'job_id': job_id, 'name': f'{line}-new-figures'})
    assert saved.status_code == 200, saved.text
    history = user_client.get(f"/api/evaluate/history/{saved.json()['data']['evaluation_id']}").json()['data']
    assert {fig['type'] for fig in history['figures']} == types
    for fig in history['figures']:
        assert user_client.get(fig['url']).content.startswith(b'\x89PNG\r\n\x1a\n')


def test_multi_import_retains_legacy_file_and_reads_identity(tmp_path, monkeypatch):
    from app import config
    from app.services import uploads

    monkeypatch.setattr(config, "UPLOADS_DIR", tmp_path)
    legacy = b"commit_hash,contains_bug,risk_score,predicted_label,threshold\na,1,0.6,0,0.9\nb,0,0.1,0,0.9\n"
    modern = b"commit_hash,contains_bug,risk_score,model_name,algorithm\nb,0,0.2,M,lr\na,1,0.7,M,lr\n"
    first = uploads.save_prediction_upload("u", "legacy.csv", legacy)
    second = uploads.save_prediction_upload("u", "modern.csv", modern)
    assert second["meta"]["model_name"] == "M"
    assert second["meta"]["algorithm"] == "lr"
    assert first["path"].is_file()
    a = evaluate._sample_labels(artifacts.read_table(first["path"])[1])
    b = evaluate._sample_labels(artifacts.read_table(second["path"])[1])
    assert not evaluate._comparison_warning(a, b)
    assert evaluate._comparison_warning(a, {"a": 0, "b": 0})
    assert evaluate._comparison_warning(a, {"c": 1, "b": 0})
    assert evaluate._comparison_warning(a, None)
    with pytest.raises(AppError, match="拆分"):
        uploads.save_prediction_upload("u", "mixed.csv", modern + b"c,0,0.3,N,lr\n")
    with pytest.raises(AppError, match="真实标签"):
        uploads.save_prediction_upload("u", "bad.csv", b"contains_bug,risk_score\n,0.9\n")


def test_comparison_export_preserves_order_and_shared_threshold():
    models = [{"model_label": name, "source_label": name, "sample_count": 2, "pos": 1,
               "neg": 1, "metrics": {"accuracy": score}} for name, score in [("A", 1), ("B", 0.5)]]
    columns, rows = evaluate.export_table({"models": models, "metric_names": ["accuracy"], "threshold": 0.4})
    assert "accuracy" in columns
    assert [(row["model_name"], row["accuracy"], row["threshold"]) for row in rows] == [
        ("A", 1, 0.4), ("B", 0.5, 0.4)
    ]
