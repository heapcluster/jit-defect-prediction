# 单元测试提示词归档：特征、SZZ 与预测逻辑

生成工具：CodeBuddy（Claude Opus 6）；日期：2026-12-01。
关联测试文件：`tests/backend/test_features.py`、`tests/backend/test_szz.py`、`tests/backend/test_predict.py`。

## 生成目标

给特征提取、SZZ 打标和预测流程的核心逻辑写隔离的 pytest 用例，覆盖正常、边界和异常输入。

## 提示词（原文）

> 你是一名熟悉 JIT 缺陷预测系统的测试工程师。请为以下核心逻辑编写隔离的 pytest 单元测试：
>
> - `data_model/features.py`：`_is_fix`、`_subsystem`、`_entropy`、`_History.update`、`_History.recent_count`、`_features_from_state`、`feature_vector`
> - `data_model/szz.py`：`_removed_ranges`、`introducing_commits`、`label_commits`
> - `backend/app/services/predict.py`：`_features`、`_feature_count`、`preflight`、`run_predict`、`public_row`
>
> 业务背景：系统按 Kamei 14 维专家特征与 CodeBERT 语义向量两条线做缺陷预测；SZZ 用修复提交回溯引入提交；预测接口输出 `risk_score` 与 `predicted_label`，阈值为 0–1。
>
> 约束：
> 1. GitPython、Git 仓库、数据库 Session、模型加载与推理必须全部用 Stub/Mock 隔离，禁止访问真实仓库或模型文件。
> 2. 每个函数覆盖正常、边界、异常三类输入；断言针对核心业务输出（如风险分数范围、阈值判定、回溯出的引入提交、标签映射）。
> 3. 使用参数化测试，AAA 结构，测试名清晰。
> 4. 文件头与每条用例按考核说明标注 AI 来源。
> 5. 核心预测断言需单独列出，供人工逐条复核。

## 传给 AI 的材料

- `data_model/features.py`
- `data_model/szz.py`
- `backend/app/services/predict.py`

## 人工审核与修改记录

2026-12-03 逐条对着源码核过，修改后采纳。

- 特征提取：14 个值一项一项对过，并确认历史里只放了当前提交之前的内容；补了只看最近 90 天时的窗口边界用例。
- SZZ 打标：注释说“不覆盖已有标签”，原来只给一个修复提交根本测不到，改成两个修复提交指向同一处；补了提交查询失败时应该跳过的用例。
- 预测：风险分数边界和模型类型校验见评估指标那份归档，这里只核了特征列和预检流程。

没有弃用的用例。详细过程见 `../人工修改说明.md`。
