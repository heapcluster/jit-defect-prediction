# 系统执行证据索引

## 12 月 10 日 · 五项缺陷修复后

[系统和验收共用的复验](../../acceptance_test/2026-12-10-defect-regression.md) · [自动化复验](../../acceptance_test/execution_records/2026-12-10-defect-regression/自动化复验.json)

## 12 月 9 日 · 主分支合入后

系统和验收共用同一组证据。ST-04、09、11、14、25 的输入、导出和存储核验见[接口记录](../../acceptance_test/execution_records/2026-12-09-post-merge/api-results.json)。ST-08、ST-N04 的错误提示、恢复和重试见[浏览器记录](../../acceptance_test/execution_records/2026-12-09-post-merge/browser-results.json)。缺陷与对应操作见[逐项补测说明](../../acceptance_test/2026-12-09-post-merge.md)。

## 12 月 4 日 · 首轮测试

下表为候选版本 main@b8ded41 的样本与结果。后续清洗规则的变化见上方补测说明。

| 用例 | 可复核的结果或文件 |
| --- | --- |
| ST-01 至 ST-06、ST-10、ST-12 至 ST-14、ST-16、ST-18、ST-20 | [主链路与异常 HTTP 记录](2026-12-04/http-results-rerun.json) |
| ST-07～09 | [attrs 收集、导出和保存](2026-12-04/followup-collection-attrs.json) · [无缓存预检](2026-12-04/followup-collection-cold.json) · [无缺陷 issue 样本](2026-12-04/followup-collection.json) · [空窗和重复保存](2026-12-04/followup-collection-boundaries.json) |
| ST-11、ST-15、ST-17 | [清洗、训练和预测接口补测](2026-12-04/followup-api.json) |
| ST-19、ST-21 | [源码与 Git 对照](2026-12-04/followup-source-localization.json) · [定位图](2026-12-04/ST-19-source-location.png) · [切到第二条](2026-12-04/ST-21-B.png) · [切回第一条](2026-12-04/ST-21-A-return.png) |
| ST-22、ST-24 | [评估历史和导出复测](2026-12-04/eval-recheck.json)、[阈值复算](2026-12-04/eval-confirmation.json) |
| ST-23 | [缺标签截图](2026-12-04/ST-23-缺少真实标签.png)、[缺标签样本](2026-12-04/ST-23-missing-label.csv)、[单类别样本](2026-12-04/ST-23-single-class.csv) |
| ST-25、ST-BUG-01 | [人工复测截图](2026-12-04/ST-BUG-01-人工复测.png)、[任务回读](2026-12-04/ST-BUG-01-人工复测.json)、[复现样本](2026-12-04/expert-61-duplicate.csv) |
| ST-N01 | [性能报告和原始结果索引](../performance/performance_report.md) |
| ST-N02 | [三浏览器结果](2026-12-04/followup-source-browser.json) · [Chrome](2026-12-04/ST-N02-Chrome-collect-results.png) · [Edge](2026-12-04/ST-N02-Edge-collect-results.png) · [Firefox](2026-12-04/ST-N02-Firefox-collect-results.png) |
| ST-N03 | [会话失效与数据隔离检查](../2026-12-04-execution.md) |
| ST-N04 | [评估刷新、重登与重置](../../acceptance_test/execution_records/2026-12-04/followup-browser.json)，运行中切页和重试待补 |

[系统用例表](../test_cases.xlsx)记录了执行状态和实际结果。
