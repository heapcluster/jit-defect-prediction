# 提示词：生成特征、SZZ 与预测逻辑单元测试

## 基本信息
- 使用工具：CodeBuddy（Claude Opus 6）
- 使用日期：2026-12-01
- 关联测试文件：`tests/test_features.py`、`tests/test_szz.py`、`tests/test_predict.py`

## 提示词原文
你是一名熟悉 JIT 缺陷预测系统的测试工程师。请为以下核心逻辑编写隔离的 pytest 单元测试：

- `data_model/features.py`：`_is_fix`、`_subsystem`、`_entropy`、`_History.update`、`_History.recent_count`、`_features_from_state`、`feature_vector`
- `data_model/szz.py`：`_removed_ranges`、`introducing_commits`、`label_commits`
- `backend/app/services/predict.py`：`_features`、`_feature_count`、`preflight`、`run_predict`、`public_row`

业务背景：系统按 Kamei 14 维专家特征与 CodeBERT 语义向量两条线做缺陷预测；SZZ 用修复提交回溯引入提交；预测接口输出 `risk_score` 与 `predicted_label`，阈值为 0–1。

约束：
1. GitPython、Git 仓库、数据库 Session、模型加载与推理必须全部用 Stub/Mock 隔离，禁止访问真实仓库或模型文件。
2. 每个函数覆盖正常、边界、异常三类输入；断言针对核心业务输出（如风险分数范围、阈值判定、回溯出的引入提交、标签映射）。
3. 使用参数化测试，AAA 结构，测试名清晰。
4. 文件头与每条用例按考核说明标注 AI 来源。
5. 核心预测断言需单独列出，供人工逐条复核。

## 大模型输出摘要
生成了 3 个测试文件：用 Stub commit/history 验证 14 维专家特征计算；用 FakeRepo/FakeGit 验证 SZZ 回溯与打标；用 Mock Session、Mock 模型与 Mock 推理验证预测预检、阈值判定、风险分数范围与统一错误包装。

## 人工审核与修改记录
- 审核结果：修改后采纳（2026-12-03 逐条对照 `features.py`、`szz.py`、`predict.py` 复核）
- 修改内容：
  - `test_features.py`：逐个核对 14 维特征输出（`ns/nd/nf/la/ld/lt/fix/ndev/age/nuc/exp/rexp/sexp`）与 `_features_from_state` 实现一致，确认 `_History` 只喂入前序提交；新增 `recent_count` 的 90 天窗口右边界用例。
  - `test_szz.py`：原用例注释写"不覆盖已有标签"但只给 1 个修复提交，未触发 `is_bug_inducing == 0` 判断，改为两个修复提交回溯到同一引入提交并断言保留首个；新增 blame 抛 `GitCommandError` 时跳过的异常分支用例。
  - `test_predict.py`：见 `unit_backend_metrics_predict_01.md`。
- 弃用原因：无。
- 详见：`../review_record.md` 第 3.4–3.5 节、问题清单 R-04/R-11。
