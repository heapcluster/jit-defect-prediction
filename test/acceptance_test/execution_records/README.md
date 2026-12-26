# 验收执行证据索引

**12 月 26 日 · 616b497**　[本轮证据](regression/2026-12-26-616b497/README.md) · [逐条截图](regression/2026-12-26-616b497/截图索引.md)

## 按模块查找

- [功能验收](functional/README.md)
- [数据验收](data_validation/README.md)
- [界面验收](interface/README.md)
- [文档验收](documentation/README.md)
- [历次执行与复验](regression/README.md)

## 历史执行记录

本页按执行日期索引证据。同一用例多次执行时，用版本和输入区分结果。

## 12 月 10 日 · 五项缺陷修复后

[五项回归][证据-01] · [浏览器与接口][证据-02] · [部署][证据-03]

## 12 月 10 日 · 准确性和首次部署

[AT-15 实际标签与指标复算][证据-04] · [AT-17 部署和文档核验][证据-05] · [测试过程](regression/2026-12-10-at15-at17.md)

## 12 月 9 日 · 合入后回归

[逐项结果和缺陷][证据-06] · [接口记录][证据-07] · [页面操作记录][证据-08] · [本轮截图和原件][证据-09]

12 月 10 日补验可查看[主流程记录][证据-10]、[配置重试记录][证据-11]和[算法失败隔离记录][证据-12]。

## 12 月 4 日 · 首轮与当日复验

下表的留证状态对应 12 月 4 日。后续补齐的场景见上方回归记录。

**AT-01、02、03、06、08、10、11、12、26、27**

- **可复核的记录**：[登录、权限、清洗、训练与预测 HTTP 结果][证据-13]
- **页面留证状态**：按已执行步骤补齐截图或录屏

**AT-04**

- **可复核的记录**：[真实收集和导出核验][证据-14]
- **页面留证状态**：[收集预览][证据-15]

**AT-05**

- **可复核的记录**：[27 列输入样本][证据-16] · [CSV](data_validation/AT-05/2026-12-04/AT-05.csv) · [Excel](data_validation/AT-05/2026-12-04/AT-05.xlsx) · [逐行校验][证据-17]
- **页面留证状态**：[清洗结果][证据-18] · [导出界面][证据-19]

**AT-19～23**

- **可复核的记录**：[无缓存预检][证据-20] · [空窗口预检及重复保存][证据-21]
- **页面留证状态**：边界回归待补

**AT-09**

- **可复核的记录**：[训练取消的状态与输出核对][证据-22]
- **页面留证状态**：在途刷新待补

**AT-12**

- **可复核的记录**：[源码定位与 Git 一致][证据-23]
- **页面留证状态**：[真实行号][证据-24]，外部文件来源提示待留截图

**AT-07、24**

- **可复核的记录**：[重复哈希缺陷人工截图][证据-25]
- **页面留证状态**：已有缺陷截图，修复后补回归截图

**AT-13**

- **可复核的记录**：[阈值对照原始计算][证据-26]
- **页面留证状态**：阈值切换页面留证待补

**AT-14**

- **可复核的记录**：[人工复测及历史记录接口回读][证据-27]
- **页面留证状态**：已确认保存、读回及删除，截图待归档

**AT-15**

- **可复核的记录**：[合成数据指标与链路记录][证据-28]
- **页面留证状态**：正式检验集、指标门槛和现场结果待确认

**AT-16**

- **可复核的记录**：[三浏览器执行记录][证据-29]
- **页面留证状态**：[收集结果预览][证据-30]，逐页连续操作证据待补

**AT-18**

- **可复核的记录**：[配置读回、算法库和测试资产][证据-31]
- **页面留证状态**：页面截图待归档

**AT-22、25**

- **可复核的记录**：[Kamei 归一化及双模型训练记录][证据-13]、[语义线训练记录][证据-26]
- **页面留证状态**：其余场景待补

**AT-29**

- **可复核的记录**：[人工截图][证据-32]、[CSV][证据-33]、[Excel][证据-34]、[ROC PNG][证据-35]、[同一任务的核对结果][证据-36]
- **页面留证状态**：已归档

**AT-28**

- **可复核的记录**：[接口复验与错误位置][证据-37] · [草稿恢复人工确认][证据-38]
- **页面留证状态**：[SHAP][证据-39] · [LIME][证据-40] · [置换重要性][证据-41]

**AT-30**

- **可复核的记录**：[浏览器执行记录][证据-29]
- **页面留证状态**：[错列序][证据-42] · [空标签][证据-43] · [单类禁用][证据-44] · [刷新][证据-45] · [重登][证据-46] · [重置][证据-47]

验收用例的状态与判定以[验收用例表](../验收测试用例.xlsx)为准。测试链路的评估原件归档在[本轮证据目录](regression/2026-12-04/README.md)。

[主分支回归记录][证据-48]包含 AT-06、AT-20、AT-27、AT-28 的补充证据，以及 ST-BUG-01 的失败回归。

<!-- 链接定义 -->
[证据-01]: regression/2026-12-10-defect-regression.md
[证据-02]: regression/2026-12-10-defect-regression/浏览器与接口复验.json
[证据-03]: regression/2026-12-10-defect-regression/部署复验.json
[证据-04]: data_validation/AT-15/2026-12-10-final-checks/AT-15-复算核验.json
[证据-05]: documentation/AT-17/2026-12-10-final-checks/AT-17-部署核验.json
[证据-06]: regression/2026-12-09-post-merge.md
[证据-07]: regression/2026-12-09-post-merge/api-results.json
[证据-08]: regression/2026-12-09-post-merge/browser-results.json
[证据-09]: regression/2026-12-09-post-merge/README.md
[证据-10]: regression/2026-12-09-post-merge/ui-chain-dec10.json
[证据-11]: regression/2026-12-09-post-merge/storage-config-retry.json
[证据-12]: regression/2026-12-09-post-merge/train-algorithm-failure.json
[证据-13]: ../../system_test/execution_records/regression/2026-12-04/http-results-rerun.json
[证据-14]: ../../system_test/execution_records/collection/2026-12-04/followup-collection-attrs.json
[证据-15]: ../../system_test/execution_records/compatibility/2026-12-04/ST-N02-Chrome-collect-results.png
[证据-16]: data_validation/AT-05/2026-12-04/AT-05-Kamei-27列模拟样本.csv
[证据-17]: data_validation/AT-05/2026-12-04/AT-05-核验记录.json
[证据-18]: data_validation/AT-05/2026-12-04/AT-05-清洗结果.png
[证据-19]: data_validation/AT-05/2026-12-04/AT-05-导出界面.png
[证据-20]: ../../system_test/execution_records/collection/2026-12-04/followup-collection-cold.json
[证据-21]: ../../system_test/execution_records/collection/2026-12-04/followup-collection-boundaries.json
[证据-22]: ../../system_test/execution_records/regression/2026-12-04/followup-api.json
[证据-23]: ../../system_test/execution_records/prediction/2026-12-04/followup-source-localization.json
[证据-24]: ../../system_test/execution_records/prediction/2026-12-04/ST-19-source-location.png
[证据-25]: ../../system_test/execution_records/cleaning/2026-12-04/ST-BUG-01-人工复测.png
[证据-26]: ../../system_test/execution_records/evaluation/2026-12-04/eval-confirmation.json
[证据-27]: functional/AT-14/2026-12-04/AT-14-人工复测.json
[证据-28]: ../../system_test/execution_records/evaluation/2026-12-04/eval-recheck.json
[证据-29]: regression/2026-12-04/followup-browser.json
[证据-30]: ../../system_test/execution_records/README.md
[证据-31]: regression/2026-12-04/followup-storage.json
[证据-32]: functional/AT-29/2026-12-04/AT-29-指标和下载.png
[证据-33]: functional/AT-29/2026-12-04/AT-29.csv
[证据-34]: functional/AT-29/2026-12-04/AT-29.xlsx
[证据-35]: functional/AT-29/2026-12-04/AT-29-ROC-任务导出.png
[证据-36]: functional/AT-29/2026-12-04/AT-29-人工复测.json
[证据-37]: interface/AT-28/2026-12-04/AT-28-异常复核.json
[证据-38]: interface/AT-28/2026-12-04/AT-28-草稿恢复记录.json
[证据-39]: interface/AT-28/2026-12-04/AT-28-SHAP.png
[证据-40]: interface/AT-28/2026-12-04/AT-28-LIME.png
[证据-41]: interface/AT-28/2026-12-04/AT-28-置换重要性.png
[证据-42]: data_validation/AT-30/2026-12-04/AT-30-01-wrong-order.png
[证据-43]: data_validation/AT-30/2026-12-04/AT-30-02-empty-label.png
[证据-44]: data_validation/AT-30/2026-12-04/AT-30-03-single-class.png
[证据-45]: data_validation/AT-30/2026-12-04/AT-30-04-refresh.png
[证据-46]: data_validation/AT-30/2026-12-04/AT-30-05-relogin.png
[证据-47]: data_validation/AT-30/2026-12-04/AT-30-06-reset.png
[证据-48]: regression/2026-12-04-release-recheck.md
