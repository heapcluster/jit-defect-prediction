# 接口 train

字段契约见 [../功能点/02-数据收集.md](../功能点/02-数据收集.md) 第 4 节；训练口径见 [../功能点/04-模型训练.md](../功能点/04-模型训练.md)；任务轮询与取消见 [conventions.md](./conventions.md)。

## 1 POST /api/train/import

上传 CSV / Excel 并校验表头。文件只作输入，不登记为数据集。

请求：`multipart/form-data`，字段 `file`。

- 文件落 `temp/uploads/<user_id>/<file_id>/`；页面重置或开始新训练时清理，只作本次输入。

响应：

```json
{
  "code": 0,
  "message": "ok",
  "data": {
    "file_id": "file_8f3a1c2d",
    "line": "expert",
    "columns": ["commit_hash", "author_name", "author_date_unix_timestamp", "author_email", "author_date", "commit_message", "fix", "contains_bug", "ns", "nd", "nf", "entrophy", "la", "ld", "lt", "ndev", "age", "nuc", "exp", "rexp", "sexp"],
    "sample_count": 1200,
    "pos": 180,
    "neg": 1020,
    "time_start": "2019-01-03T10:00:00+08:00",
    "time_end": "2022-11-20T18:30:00+08:00"
  }
}
```

错误：

| code | 场景 |
|---|---|
| 40001 | 未选择文件、扩展名不支持 |
| 41301 | 文件超过 100MB |
| 42201 | 表头与专家线、语义线均不匹配，或缺列、多列、列序不符；`data.mismatch` 给出第一处不符列；提交哈希重复、非 40 位小写十六进制、时间字段或标签非法 |

## 2 POST /api/train/precheck

校验本人已保存数据集并返回可训练信息与默认算法。

请求：

```json
{ "dataset_id": "ds_..." }
```

响应：

```json
{
  "code": 0,
  "message": "ok",
  "data": {
    "line": "expert",
    "sample_count": 1200,
    "pos": 180,
    "neg": 1020,
    "time_start": "2019-01-03T10:00:00+08:00",
    "time_end": "2022-11-20T18:30:00+08:00",
    "suggested_ratios": { "train": 70, "valid": 15, "test": 15 },
    "algorithms": [
      { "algo": "xgb", "family": "boosting", "defaults": { "n_estimators": 300, "learning_rate": 0.1, "max_depth": 6 } }
    ]
  }
}
```

错误：`40001` 参数缺失、数据源为测试集或预测结果、`40401` 不存在或不属于当前用户、`42201` 缺少 `contains_bug` 列或特征列不完整。

## 3 POST /api/train/split-preview

按给定切分方式与比例返回三段各自的行数、正样本数、负样本数与提示。切分口径与 `POST /api/train/run` 完全一致（同一个切分函数），只读不写，不产生任务。

请求：

```json
{
  "source": { "kind": "dataset", "id": "ds_..." },
  "split": { "mode": "time", "ratios": { "train": 70, "valid": 15, "test": 15 } }
}
```

响应：

```json
{
  "code": 0,
  "message": "ok",
  "data": {
    "mode": "time",
    "segments": {
      "train": { "rows": 840, "pos": 126, "neg": 714 },
      "valid": { "rows": 180, "pos": 1, "neg": 179 },
      "test": { "rows": 180, "pos": 1, "neg": 179 }
    },
    "warnings": ["验证段正样本只有 1 个，Precision / Recall / F1 可能为 0"]
  }
}
```

- `segments` 固定给出 `train` / `valid` / `test` 三段；`pos + neg = rows`。
- `warnings` 按段给出提示文案，条件为：某段没有样本、某段缺类（只有正样本或只有负样本，此时 AUC 无法计算）、某段正样本少于 5 个。无提示时返回空数组。
- 只提示，不拦截训练；是否开始由用户决定。
- 标签缺失的行按负样本计入，与训练口径一致。

错误：

| code | 场景 |
|---|---|
| 40001 | 数据源类型非法、数据源不可用于训练、三段比例非正或合计不为 100、切分方式非法 |
| 40401 | 数据源不存在或不属于当前用户 |
| 42201 | 数据源行校验失败（时间字段不一致等） |

## 4 POST /api/train/run

启动训练任务。

请求：

```json
{
  "source": { "kind": "dataset", "id": "ds_..." },
  "algorithms": [
    { "algo": "xgb", "params": { "n_estimators": 300, "learning_rate": 0.1 } },
    { "algo": "rf", "params": { "n_estimators": 200 } }
  ],
  "split": { "mode": "time", "ratios": { "train": 70, "valid": 15, "test": 15 } }
}
```

- `source.kind` 取 `dataset` / `file`；`dataset` 时 `id=dataset_id`，`file` 时 `id=file_id`。
- `split.mode` 取 `time` / `random`；`random` 固定使用种子 `42`，请求不接受 `seed`。
- 时间序按 `author_date_unix_timestamp` 升序、时间相同按 `commit_hash` 升序；训练 = `floor(n × train% / 100)`，验证 = `floor(n × valid% / 100)`，测试 = 剩余行。
- `algorithms` 至少 1 个，同一模型线，不得重复 `algo`；参数只接受 `数据库/algorithm.md` 登记的键。
- 某段缺类或正样本过少不拦截训练；切分提示写入任务结果，由 `GET /api/train/results/{job_id}` 的 `warnings` 返回。

响应 `202`：

```json
{ "code": 0, "message": "ok", "data": { "job_id": "job_...", "total": 2 } }
```

错误：

| code | 场景 |
|---|---|
| 40001 | 算法为空或重复、比例非正、三比例之和不为 100、算法参数未知或类型不符 |
| 40901 | 数据源在预检后被修改或删除；全部算法训练失败（错误信息带首个失败原因） |
| 42201 | 数据源行校验失败（时间字段不一致等） |
| 42901 | 当前用户已有运行中任务 |
| 50301 | 模型依赖不可用 |

## 5 GET /api/jobs/{job_id}

训练进度轮询，响应结构同 [../约束/job-state.md](../约束/job-state.md)；`current_stage` 为当前算法名，`total` 为算法数。

## 6 POST /api/jobs/{job_id}/cancel

取消训练。取消后本轮模型与测试集全部丢弃，不可保存。

## 7 GET /api/train/results/{job_id}

响应：

```json
{
  "code": 0,
  "message": "ok",
  "data": {
    "line": "expert",
    "split_counts": { "train": 840, "valid": 180, "test": 180 },
    "segments": {
      "train": { "rows": 840, "pos": 126, "neg": 714 },
      "valid": { "rows": 180, "pos": 1, "neg": 179 },
      "test": { "rows": 180, "pos": 1, "neg": 179 }
    },
    "warnings": ["验证段正样本只有 1 个，Precision / Recall / F1 可能为 0"],
    "models": [
      {
        "model_name": "expert-xgb-8f3a1c2d",
        "algo": "xgb",
        "status": "success",
        "params": { "n_estimators": 300, "learning_rate": 0.1 },
        "metrics": {
          "train": { "accuracy": 0.91, "precision": 0.88, "recall": 0.84, "f1": 0.86, "auc": 0.93, "mcc": 0.71 },
          "valid": { "accuracy": 0.82, "precision": 0.79, "recall": 0.75, "f1": 0.77, "auc": 0.85, "mcc": 0.58 }
        },
        "framework": "sklearn",
        "format": "pkl",
        "file": { "name": "expert-xgb-8f3a1c2d.pkl", "size_bytes": 1048576, "sha256": "..." }
      }
    ],
    "failed": [],
    "test_set": { "name": "source-test-8f3a1c2d", "rows": 180, "pos": 27, "neg": 153, "file": "test.csv" }
  }
}
```

- `framework` / `format` 由算法决定：`lr`…`mlp` 为 `sklearn` / `pkl`，`dnn` / `tabnet` 为 `pytorch` / `pt`；`file.name` 的扩展名与 `format` 一致。
- `segments` 与 `warnings` 口径同 `POST /api/train/split-preview`，记录训练时实际使用的切分结果。
- 指标无法计算时返回 `null`，前端显示 `—`。
- 非本人任务返回 `40401`；未结束返回 `40901`。

## 8 POST /api/train/save

保存选中的模型与测试集。

请求：

```json
{ "job_id": "job_...", "model_names": ["expert-xgb-8f3a1c2d"], "save_test": true, "test_name": "repo-test-v1" }
```

响应：

```json
{ "code": 0, "message": "ok", "data": { "saved_models": ["expert-xgb-8f3a1c2d"], "test_dataset_id": "ds_..." } }
```

错误：

| code | 场景 |
|---|---|
| 40001 | `model_names` 为空且 `save_test=false`；测试集名非法（长度 1–128，字符规则同数据集名称） |
| 40401 | 任务或模型不存在 |
| 40901 | 结果已被丢弃 |

- 模型写入 `model` 与 `model_artifact`，artifact 记录 `framework` 与 `format`：sklearn 算法为 `sklearn` / `pkl`，`dnn` / `tabnet` 为 `pytorch` / `pt`；测试集写入 `dataset`（`source_type=split`）与 `dataset_commit`。
- 重复调用幂等：已保存的模型不重复登记；测试集名称允许重复，每次保存独立成条。

## 9 GET /api/train/outputs/{job_id}/{name}

下载模型文件，扩展名由 `model_artifact.format` 决定（`.pkl` / `.pt`）。非本人任务返回 `40401`；结果已丢弃返回 `40901`。

## 10 GET /api/train/results/{job_id}/test-set/export

导出测试集二维表。

| 参数 | 说明 |
|---|---|
| `filename` | 必填，不含扩展名 |
| `format` | `csv` / `excel` |

- 列名与顺序按字段契约，与源数据集一致。
- 非本人任务返回 `40401`；结果已丢弃或未生成测试集返回 `40901`。

## 11 页面进度

`GET/PUT /api/page-state/train`，见 [page-state.md](./page-state.md)。保存数据源、算法与超参、切分配置与最近任务 `job_id`。
