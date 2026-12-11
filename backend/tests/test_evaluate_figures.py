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
