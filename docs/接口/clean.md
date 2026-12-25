# 接口 clean

## 1 POST /api/clean/import

上传 CSV / Excel 并校验表头。

- `Content-Type: multipart/form-data`，字段名 `file`。
- 仅接受 `.csv` / `.xlsx`；总大小上限 100MB。
- Excel 只读第一个工作表，首行作为表头。
- 文件落 `temp/uploads/<user_id>/<file_id>/`；页面重置或开始新清洗时清理，只作本次输入。

响应：

```json
{
  "code": 0,
  "message": "ok",
  "data": {
    "file_id": "file_8f3a1c2d",
    "line": "expert",
    "has_label": true,
    "sample_count": 1200,
    "row_count": 1200,
    "column_count": 21,
    "pos": 180,
    "neg": 1020,
    "columns": ["commit_hash", "author_name", "author_date_unix_timestamp", "author_email", "author_date", "commit_message", "fix", "contains_bug", "ns", "nd", "nf", "entrophy", "la", "ld", "lt", "ndev", "age", "nuc", "exp", "rexp", "sexp"],
    "preview": []
  }
}
```

- `has_label` 表示表头是否含 `contains_bug`；为 `false` 时 `pos` / `neg` 为 `null`。
- `sample_count` 与 `row_count` 取值相同，前者供数据源信息条直接使用。
- `pos` / `neg` 按 `contains_bug` 解析为 1 / 0 的行数统计，与预测页、训练页的导入响应一致。

错误：

| code | 场景 | data |
|---|---|---|
| 40001 | 文件为空、格式不支持 | — |
| 41301 | 超过大小上限 | — |
| 42201 | 表头与字段契约不一致：缺列、多列、列序不符；提交哈希非 40 位小写十六进制、重复或标签非法 | `data.mismatch` / `data.invalid_rows` |

- `line` 由表头自动识别为 `expert` 或 `semantic`；两者都不匹配时按 `42201` 返回第一处不符。
- 原始 Kamei 27 列文件按公开适配规则归一化为 21 列；响应的 `columns` 始终返回归一化后的列。

## 2 POST /api/clean/run

启动清洗任务。

请求：

```json
{
  "source": { "kind": "dataset", "id": "ds_..." },
  "operations": [
    { "op": "dedup" },
    { "op": "missing" },
    { "op": "label" },
    { "op": "outlier" }
  ]
}
```

- `source.kind` 取 `dataset` / `file`；`dataset` 时 `id=dataset_id`，`file` 时 `id=file_id`。
- `dataset` 来源仅接受 `git_repo` / `upload` / `clean`，测试集与预测结果不可作为清洗输入。
- `op` 取 `dedup` / `missing` / `label` / `outlier`；其余值返回 `40001`。
- `operations` 为空返回 `40001`；数组顺序即执行顺序。前端固定按 `dedup` → `missing` → `label` → `outlier` 提交，不提供调整入口。
- 四项操作均不接受任何参数，传参返回 `40001`「未知清洗参数」。
- `missing` 固定为删除含缺失的行，判定范围为该线允许清洗的全部列。
- `label` 删除 `contains_bug` 不能解析为 0 / 1 的行。
- `outlier` 按 IQR 判定极端值并整行丢弃，只作用于专家线 14 个数值特征列，语义线跳过该步骤。
- `dedup` 按改动内容指纹去重，保留指纹首次出现的那一行；指纹口径见 [../功能点/03-数据清洗.md](../功能点/03-数据清洗.md) 第 4.1 节。
- 勾选 `dedup` 但数据源不含改动内容指纹时返回 `40001`：上传文件没有指纹；未采集指纹的旧数据集提示重新收集。
- 语义线只允许操作元数据列与 `contains_bug`，向量列原样保留。

响应 `202`：

```json
{ "code": 0, "message": "ok", "data": { "job_id": "job_..." } }
```

错误：

| code | 场景 |
|---|---|
| 40001 | 操作未知、参数未知或越界、目标列不存在、数据源缺少改动内容指纹 |
| 40401 | 数据集或导入记录不存在、不属于当前用户 |
| 42901 | 当前用户已有运行中任务 |

## 3 GET /api/clean/results/{job_id}/steps

返回每步统计快照。

```json
{
  "code": 0,
  "message": "ok",
  "data": {
    "steps": [
      { "op": "dedup", "before": 1200, "after": 1180, "changed": 20, "stats": { "pos": 170, "neg": 1010 } }
    ]
  }
}
```

- 每个操作一项，按执行顺序返回；无变化时 `changed` 为 0。

## 4 GET /api/clean/results/{job_id}/rows

分页预览清洗结果，字段与规则同 [collect.md](collect.md) 第 5 节：专家线 4 个元数据列加全部 14 维特征，语义线只有 4 个元数据列。

## 5 GET /api/clean/results/{job_id}/export

导出清洗结果。

| 参数 | 说明 |
|---|---|
| `filename` | 必填，不含扩展名 |
| `format` | `csv` / `excel` |

- 列名、顺序、数量与归一化后的输入一致；原始 Kamei 27 列导入后统一导出公开核心 21 列。

## 6 幂等与覆盖

- 未重置时重新执行覆盖当前结果；保存时按覆盖键定位：基于已保存数据集用 `clean|parent_dataset_id|ops_hash`，基于上传文件用 `upload|file_sha256|ops_hash`；键相同则覆盖原数据集，不同则新建。
- `file_sha256` 取导入文件在 `import.json` 中登记的哈希；`ops_hash` 为操作按名称排序并补齐默认参数后的 JSON 哈希，四项操作均无参数。
- 覆盖不检查下游引用；已训练模型与预测结果保留。
- 保存数据集走 `POST /api/datasets`，`job_id` 幂等。
