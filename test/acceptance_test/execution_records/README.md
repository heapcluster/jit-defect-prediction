# 验收执行证据索引

本页按执行日期索引证据。同一用例多次执行时，用版本和输入区分结果。

## 12 月 25 日 · 当前工作区隔离库复验

新建隔离库 `jit_verify_20261225`（专用账号 `jit_verify`），未使用 `jit_demo`/`jit_test`。[复验记录与汇总](2026-12-25-current-baseline/复验记录.md) · [负责人逐项确认表](2026-12-25-current-baseline/负责人确认表.md) · [后端集成测试](2026-12-25-current-baseline/pytest-backend.log) · [集成/单元/infra-CI](2026-12-25-current-baseline/pytest-integration.log) · [前端测试与构建](2026-12-25-current-baseline/vitest.log) · [10 并发 Locust 统计](2026-12-25-current-baseline/locust-10u_stats.csv)（及 `_failures.csv`、`_stats_history.csv`、`locust-10u.log`）· [CBS API 级实测 6 条](2026-12-25-current-baseline/cbs_api_probe.json) · [CBS API 级实测 14 条](2026-12-25-current-baseline/cbs_api_probe2.json)。本轮为 API/文件级与性能实测，页面 UI 走查与截图仍待人工补齐。

## 12 月 10 日 · 五项缺陷修复后

[五项回归](../2026-12-10-defect-regression.md) · [浏览器与接口](2026-12-10-defect-regression/浏览器与接口复验.json) · [部署](2026-12-10-defect-regression/部署复验.json)

## 12 月 10 日 · 准确性和首次部署

[AT-15 实际标签与指标复算](2026-12-10-final-checks/AT-15-复算核验.json) · [指标 Excel](2026-12-10-final-checks/AT-15-metrics.xlsx) · [指标表格预览](2026-12-10-final-checks/AT-15-metrics.md) · [AT-17 部署和文档核验](2026-12-10-final-checks/AT-17-部署核验.json) · [测试过程](../2026-12-10-at15-at17.md)

## 12 月 9 日 · 合入后回归

[逐项结果和缺陷](../2026-12-09-post-merge.md) · [接口记录](2026-12-09-post-merge/api-results.json) · [页面操作记录](2026-12-09-post-merge/browser-results.json) · [本轮截图和原件](2026-12-09-post-merge/)

12 月 10 日补验可查看[主流程记录](2026-12-09-post-merge/ui-chain-dec10.json)、[配置重试记录](2026-12-09-post-merge/storage-config-retry.json)和[算法失败隔离记录](2026-12-09-post-merge/train-algorithm-failure.json)。

## 12 月 4 日 · 首轮与当日复验

下表的留证状态对应 12 月 4 日。后续补齐的场景见上方回归记录。

| 验收用例 | 可复核的记录 | 页面留证状态 |
| --- | --- | --- |
| AT-01、02、03、06、08、10、11、12、26、27 | [登录、权限、清洗、训练与预测 HTTP 结果](../../system_test/execution_records/2026-12-04/http-results-rerun.json) | 按已执行步骤补齐截图或录屏 |
| AT-04 | [真实收集和导出核验](../../system_test/execution_records/2026-12-04/followup-collection-attrs.json) | [收集预览](../../system_test/execution_records/2026-12-04/ST-N02-Chrome-collect-results.png) |
| AT-05 | [27 列输入样本](2026-12-04/AT-05-Kamei-27列模拟样本.csv) · [CSV](2026-12-04/AT-05.csv) · [Excel](2026-12-04/AT-05.xlsx) · [表格预览](2026-12-04/AT-05.md) · [逐行校验](2026-12-04/AT-05-核验记录.json) | [清洗结果](2026-12-04/AT-05-清洗结果.png) · [导出界面](2026-12-04/AT-05-导出界面.png) |
| AT-19～23 | [无缓存预检](../../system_test/execution_records/2026-12-04/followup-collection-cold.json) · [空窗口预检及重复保存](../../system_test/execution_records/2026-12-04/followup-collection-boundaries.json) | 边界回归待补 |
| AT-09 | [训练取消的状态与输出核对](../../system_test/execution_records/2026-12-04/followup-api.json) | 在途刷新待补 |
| AT-12 | [源码定位与 Git 一致](../../system_test/execution_records/2026-12-04/followup-source-localization.json) | [真实行号](../../system_test/execution_records/2026-12-04/ST-19-source-location.png)，外部文件来源提示待留截图 |
| AT-07、24 | [重复哈希缺陷人工截图](../../system_test/execution_records/2026-12-04/ST-BUG-01-人工复测.png) | 已有缺陷截图，修复后补回归截图 |
| AT-13 | [阈值对照原始计算](../../system_test/execution_records/2026-12-04/eval-confirmation.json) | 阈值切换页面留证待补 |
| AT-14 | [人工复测及历史记录接口回读](2026-12-04/AT-14-人工复测.json) | 已确认保存、读回及删除，截图待归档 |
| AT-15 | [合成数据指标与链路记录](../../system_test/execution_records/2026-12-04/eval-recheck.json) · [Excel 指标](2026-12-04/metrics.xlsx) · [表格预览](2026-12-04/metrics.md) · [正式检验集复算核验](2026-12-10-final-checks/AT-15-复算核验.json) | 按本轮确认的 ≥80% 门槛，以 84.56% 准确率判定通过 |
| AT-16 | [三浏览器执行记录](2026-12-04/followup-browser.json) | [收集结果预览](../../system_test/execution_records/README.md)，逐页连续操作证据待补 |
| AT-18 | [配置读回、算法库和测试资产](2026-12-04/followup-storage.json) | 页面截图待归档 |
| AT-22、25 | [Kamei 归一化及双模型训练记录](../../system_test/execution_records/2026-12-04/http-results-rerun.json)、[语义线训练记录](../../system_test/execution_records/2026-12-04/eval-confirmation.json) | 其余场景待补 |
| AT-29 | [人工截图](2026-12-04/AT-29-指标和下载.png)、[CSV](2026-12-04/AT-29.csv)、[Excel](2026-12-04/AT-29.xlsx)、[表格预览](2026-12-04/AT-29.md)、[ROC PNG](2026-12-04/AT-29-ROC-任务导出.png)、[同一任务的核对结果](2026-12-04/AT-29-人工复测.json) | 已归档 |
| AT-28 | [接口复验与错误位置](2026-12-04/AT-28-异常复核.json) · [草稿恢复人工确认](2026-12-04/AT-28-草稿恢复记录.json) | [SHAP](2026-12-04/AT-28-SHAP.png) · [LIME](2026-12-04/AT-28-LIME.png) · [置换重要性](2026-12-04/AT-28-置换重要性.png) |
| AT-30 | [浏览器执行记录](2026-12-04/followup-browser.json) | [错列序](2026-12-04/AT-30-01-wrong-order.png) · [空标签](2026-12-04/AT-30-02-empty-label.png) · [单类禁用](2026-12-04/AT-30-03-single-class.png) · [刷新](2026-12-04/AT-30-04-refresh.png) · [重登](2026-12-04/AT-30-05-relogin.png) · [重置](2026-12-04/AT-30-06-reset.png) |

验收用例的状态与判定以[验收用例表](../acceptance_cases.xlsx)为准。测试链路的评估原件归档在[本轮证据目录](2026-12-04/)。


[主分支回归记录](../2026-12-04-release-recheck.md)包含 AT-06、AT-20、AT-27、AT-28 的补充证据，以及 ST-BUG-01 的失败回归。
