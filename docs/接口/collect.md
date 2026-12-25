# 接口 collect

字段契约见 [../功能点/02-数据收集.md](../功能点/02-数据收集.md) 第 4 节。

## 1 GET /api/collect/branches

查询仓库分支。

| 参数 | 位置 | 说明 |
|---|---|---|
| `repo_url` | query | 必填，GitHub / Gitee 公开仓库地址 |

响应：

```json
{
  "code": 0,
  "message": "ok",
  "data": {
    "platform": "github",
    "default_branch": "main",
    "branches": ["main", "dev"]
  }
}
```

错误：

| code | 场景 | 页面主文案 |
|---|---|---|
| 40001 | 地址为空、域名不支持、格式无法归一化 | 指出地址具体错误，不提供重试 |
| 40401 | 仓库不存在或非公开 | “仓库不存在或不是公开仓库，请检查地址” |
| 50301 | 平台限流、网络不可达或平台服务异常 | 按 `data.reason` 分级，临时故障提供「重试」 |

`50301` 的 `data` 结构：

```json
{
  "reason": "rate_limited",
  "detail": "HTTP 403: rate limit exceeded",
  "retry_after_seconds": 600
}
```

- `reason` 取 `rate_limited` / `network_unavailable` / `platform_unavailable`。
- `rate_limited`：主文案“平台接口限流，请稍后重试”；能取得重置时间时返回 `retry_after_seconds`，否则为 `null`。
- `network_unavailable`：主文案“无法连接代码托管平台，请检查网络或代理后重试”。
- `platform_unavailable`：主文案“平台服务暂时不可用，请稍后重试”。
- `detail` 只保留必要的平台状态码、限流信息或短网络原因；不得返回完整堆栈、请求头、凭据或整段 git stderr。
- 前端不得把三类 `50301` 合并成“平台接口不可用”或“接口失败”。

## 2 GET /api/collect/commit-range

查询所选分支上可收集提交的时间范围，供页面约束起止日期。

| 参数 | 位置 | 说明 |
|---|---|---|
| `repo_url` | query | 必填，GitHub / Gitee 公开仓库地址 |
| `branch` | query | 必填，分支名 |

响应：

```json
{
  "code": 0,
  "message": "ok",
  "data": {
    "platform": "github",
    "branch": "master",
    "min_date": "2010-11-20",
    "max_date": "2026-02-23",
    "commit_count": 503
  }
}
```

- 口径与预检一致：取该分支全部非合并提交并排除分支根提交，`min_date` / `max_date` 是这些提交 author date 按 UTC 折算后的最早、最晚日期。
- 分支没有可收集提交时 `min_date` 与 `max_date` 为 `null`，`commit_count` 为 0；页面此时不约束日期。
- 该端点需要克隆仓库并遍历分支历史，耗时与预检同量级；仓库按共享缓存复用，不按用户重复克隆。
- 错误同第 1 节：`40001` 地址或分支非法、`40401` 仓库不存在或非公开、`50301` 按 `data.reason` 分级。

## 3 POST /api/collect/precheck

统计规模并给出预估，不启动任务。

请求：

```json
{
  "repo_url": "https://github.com/owner/repo",
  "branch": "main",
  "since": "2024-01-01",
  "until": "2024-12-31",
  "mode": "expert"
}
```

- `mode` 取 `expert` / `semantic`，默认 `expert`；预估耗时按所选模型线计算（单条 0.3 秒 / 1.0 秒）。
- `since` / `until` 均可省略或为 `null`，格式为 `YYYY-MM-DD`；按 UTC author date 过滤，起止日期均包含当天，规则见功能点第 4.4 节。
- `since` 早于分支最早提交日或 `until` 晚于分支最晚提交日时返回 `40001`，边界取自第 2 节的 `min_date` / `max_date`；边界当日合法。
- 修改分支、时间窗或解析方式后旧预检失效；预检为纯手动，仅用户点击「预检并估算耗时」时请求，前端不自动重算。

响应：

```json
{
  "code": 0,
  "message": "ok",
  "data": {
    "platform": "github",
    "since": "2024-01-01",
    "until": "2024-12-31",
    "commit_count": 1200,
    "issue_count": 86,
    "window_issue_count": 40,
    "fix_commit_count": 52,
    "associated_issue_count": 61,
    "format_issues": [],
    "warnings": [],
    "estimate_seconds": 540,
    "warn_level": "yellow"
  }
}
```

- `commit_count` 为时间窗内、排除分支根提交后的非合并样本数；`issue_count` 为分支全历史可用的缺陷 issue 数，不随时间窗缩小（SZZ 需用窗外修复提交标窗内引入提交）；`window_issue_count` 为创建时间落在窗内的缺陷 issue 数，仅作展示参考，不参与打标与开始判定。
- `fix_commit_count` 为缺陷 issue 关联到的修复提交数，`associated_issue_count` 为关联成功的 issue 数；预检阶段即完成关联，关联不到修复提交时无法打标，前端禁止开始。
- `format_issues` 为窗内提交的格式问题列表（提交哈希非法、提交时间与时间戳不一致），最多 20 条，非空时前端禁止开始。
- `warnings` 为不阻断的环境提醒，例如语义线编码器不可用。
- `warn_level` 取 `none` / `yellow` / `red`，阈值取当前用户配置。
- `estimate_seconds = 30 + issue_count × 0.05 + commit_count × 单条耗时`，为单一预估数值，不返回区间。
- `commit_count=0` 时正常返回预检结果，但前端禁止开始；`issue_count=0`、`fix_commit_count=0` 或 `format_issues` 非空时同样提示原因并禁止开始。
- 错误：`40001` 地址、日期或 `mode` 非法（含 `since > until`，以及起止日期越出分支提交时间范围）、`40401` 仓库不存在或非公开、`50301` 按第 1 节返回分级平台错误。

## 4 POST /api/collect/run

启动收集任务。

请求：

```json
{
  "repo_url": "https://github.com/owner/repo",
  "branch": "main",
  "since": "2024-01-01",
  "until": "2024-12-31",
  "mode": "expert"
}
```

- 请求参数必须与最近一次成功预检一致；时间窗只过滤结果样本，issue 拉取、修复提交关联、SZZ 回溯与历史特征仍使用完整分支历史。
- `mode` 取 `expert` / `semantic`。
- 只支持公开仓库，无需登录、不需要页面提供 Token。

响应 `202`：

```json
{ "code": 0, "message": "ok", "data": { "job_id": "job_..." } }
```

错误：

| code | 场景 |
|---|---|
| 40001 | 参数非法、模式不在枚举内、分支为空、日期非法、起止倒置或越出分支提交时间范围 |
| 40901 | 时间窗内无样本、仓库无缺陷 issue、全部缺陷 issue 均未关联到修复提交，或参数与成功预检不一致 |
| 42901 | 当前用户已有运行中任务 |
| 50301 | 平台限流、网络不可达或平台服务异常，`data.reason` 同第 1 节 |

## 5 GET /api/collect/results/{job_id}/rows

分页预览结果，只返回核心字段。

| 参数 | 说明 |
|---|---|
| `page` / `page_size` | 分页，默认 1 / 20，最大 100 |

响应：

```json
{
  "code": 0,
  "message": "ok",
  "data": {
    "summary": { "total": 1200, "pos": 180, "neg": 1020 },
    "columns": ["commit_hash", "author_date", "author_name", "contains_bug", "fix", "ns", "nd", "nf", "entrophy", "la", "ld", "lt", "ndev", "age", "nuc", "exp", "rexp", "sexp"],
    "items": [],
    "total": 1200,
    "page": 1,
    "page_size": 20
  }
}
```

- 结果来自产物文件，不要求先入库；按结果行顺序返回。
- `contains_bug` 与 `fix` 在 JSON 中为布尔值；导出 CSV / Excel 时为 `True` / `False`。
- 专家线核心字段为 4 个元数据列加全部 14 维 Kamei 特征，共 18 列；语义线核心字段只有 `commit_hash`、`author_date`、`author_name`、`contains_bug` 四列，不返回 768 维向量列（单个维度无可读含义）。完整列只在导出文件中。
- 非本人任务返回 `40401`。

## 6 GET /api/collect/results/{job_id}/export

导出完整二维表。

| 参数 | 说明 |
|---|---|
| `filename` | 必填，不含扩展名；非法字符返回 `40001` |
| `format` | `csv` / `excel` |

- 返回文件流，`Content-Disposition` 带文件名。
- CSV 为 UTF-8 BOM，逗号分隔；Excel 首行为表头。
- 专家线固定为公开核心 21 列，语义线为 775 列；列名与顺序严格按字段契约，不附加 `project`、归属与追溯列。
- 导出文件可直接作为清洗、训练或预测输入；原始 Kamei 27 列文件的适配规则见功能点第 4.3 节。

## 7 状态与幂等

- 未重置时重新执行覆盖当前未保存结果；重置或开始新流程后再执行才产生新结果。
- 再次保存时按 `collect|repo_name 小写|branch|line|since|until` 的 SHA-256 覆盖键定位已保存数据集，空日期以空串参与规范化；命中则更新，否则新建。不同时间窗不得覆盖同一数据集，仅重新执行不写库。
- 时间窗随任务参数持久化，并在数据集详情返回；覆盖不检查下游引用，已训练模型与预测结果保留，模型权重不变。
- 保存数据集走 `POST /api/datasets`，`job_id` 幂等。
