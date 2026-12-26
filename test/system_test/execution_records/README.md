# 系统执行证据索引

**12 月 26 日 · 616b497**　[本轮证据](../../acceptance_test/execution_records/regression/2026-12-26-616b497/README.md) · [逐条截图](../../acceptance_test/execution_records/regression/2026-12-26-616b497/截图索引.md)

## 按模块查找

- [数据收集](collection/README.md)
- [数据清洗](cleaning/README.md)
- [模型预测与解释](prediction/README.md)
- [模型评估](evaluation/README.md)
- [浏览器兼容](compatibility/README.md)
- [历次执行与复验](regression/README.md)

## 登录与会话

- ST-01～03：[登录及主链路 HTTP 记录][证据-01]
- ST-N03：[12 月 4 日测试记录](regression/2026-12-04-execution.md)

## 数据存储

- ST-04～06：[主链路 HTTP 记录][证据-01]

## 模型训练

- ST-13～15：[接口补测][证据-02]
- [主链路 HTTP 记录][证据-01]

## 历史执行记录

## 12 月 10 日 · 五项缺陷修复后

[系统和验收共用的复验][证据-03] · [自动化复验][证据-04]

## 12 月 9 日 · 主分支合入后

系统和验收共用同一组证据。ST-04、09、11、14、25 的输入、导出和存储核验见[接口记录][证据-05]。ST-08、ST-N04 的错误提示、恢复和重试见[浏览器记录][证据-06]。缺陷与对应操作见[逐项补测说明][证据-07]。

## 12 月 4 日 · 首轮测试

下表为候选版本 main@b8ded41 的样本与结果。后续清洗规则的变化见上方补测说明。

**ST-01 至 ST-06、ST-10、ST-12 至 ST-14、ST-16、ST-18、ST-20**

- **可复核的结果或文件**：[主链路与异常 HTTP 记录][证据-01]

**ST-07～09**

- **可复核的结果或文件**：[attrs 收集、导出和保存][证据-08] · [无缓存预检][证据-09] · [无缺陷 issue 样本][证据-10] · [空窗和重复保存][证据-11]

**ST-11、ST-15、ST-17**

- **可复核的结果或文件**：[清洗、训练和预测接口补测][证据-02]

**ST-19、ST-21**

- **可复核的结果或文件**：[源码与 Git 对照][证据-12] · [定位图][证据-13] · [切到第二条](prediction/2026-12-04/ST-21-B.png) · [切回第一条][证据-14]

**ST-22、ST-24**

- **可复核的结果或文件**：[评估历史和导出复测][证据-15]、[阈值复算][证据-16]

**ST-23**

- **可复核的结果或文件**：[缺标签截图][证据-17]、[缺标签样本][证据-18]、[单类别样本][证据-19]

**ST-25、ST-BUG-01**

- **可复核的结果或文件**：[人工复测截图][证据-20]、[任务回读][证据-21]、[复现样本][证据-22]

**ST-N01**

- **可复核的结果或文件**：[性能报告和原始结果索引][证据-23]

**ST-N02**

- **可复核的结果或文件**：[三浏览器结果][证据-24] · [Chrome][证据-25] · [Edge][证据-26] · [Firefox][证据-27]

**ST-N03**

- **可复核的结果或文件**：[会话失效与数据隔离检查](regression/2026-12-04-execution.md)

**ST-N04**

- **可复核的结果或文件**：[评估刷新、重登与重置][证据-28]，运行中切页和重试待补

[系统用例表](../系统测试用例.xlsx)记录了执行状态和实际结果。

<!-- 链接定义 -->
[证据-01]: regression/2026-12-04/http-results-rerun.json
[证据-02]: regression/2026-12-04/followup-api.json
[证据-03]: ../../acceptance_test/execution_records/regression/2026-12-10-defect-regression.md
[证据-04]: ../../acceptance_test/execution_records/regression/2026-12-10-defect-regression/自动化复验.json
[证据-05]: ../../acceptance_test/execution_records/regression/2026-12-09-post-merge/api-results.json
[证据-06]: ../../acceptance_test/execution_records/regression/2026-12-09-post-merge/browser-results.json
[证据-07]: ../../acceptance_test/execution_records/regression/2026-12-09-post-merge.md
[证据-08]: collection/2026-12-04/followup-collection-attrs.json
[证据-09]: collection/2026-12-04/followup-collection-cold.json
[证据-10]: collection/2026-12-04/followup-collection.json
[证据-11]: collection/2026-12-04/followup-collection-boundaries.json
[证据-12]: prediction/2026-12-04/followup-source-localization.json
[证据-13]: prediction/2026-12-04/ST-19-source-location.png
[证据-14]: prediction/2026-12-04/ST-21-A-return.png
[证据-15]: evaluation/2026-12-04/eval-recheck.json
[证据-16]: evaluation/2026-12-04/eval-confirmation.json
[证据-17]: evaluation/2026-12-04/ST-23-缺少真实标签.png
[证据-18]: evaluation/2026-12-04/ST-23-missing-label.csv
[证据-19]: evaluation/2026-12-04/ST-23-single-class.csv
[证据-20]: cleaning/2026-12-04/ST-BUG-01-人工复测.png
[证据-21]: cleaning/2026-12-04/ST-BUG-01-人工复测.json
[证据-22]: cleaning/2026-12-04/expert-61-duplicate.csv
[证据-23]: ../performance/性能测试报告.md
[证据-24]: compatibility/2026-12-04/followup-source-browser.json
[证据-25]: compatibility/2026-12-04/ST-N02-Chrome-collect-results.png
[证据-26]: compatibility/2026-12-04/ST-N02-Edge-collect-results.png
[证据-27]: compatibility/2026-12-04/ST-N02-Firefox-collect-results.png
[证据-28]: ../../acceptance_test/execution_records/regression/2026-12-04/followup-browser.json
