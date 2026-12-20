# 验收测试

> 🟠 **待验收** · 历史用例共 30 条，29 条通过、AT-15 达标待确认。原报告记录的复验源码为 `cae1850d`，目标提交为 `main@9331701`。最新完整验收结果尚未记录。

## 1. 核心交付文件

| 文件                                     | 用途                    |
| ---------------------------------------- | ----------------------- |
| [验收方案](acceptance_plan.md)           | 范围、标准、环境与分工  |
| [验收用例](acceptance_cases.xlsx)        | 30 条历史用例及实际结果 |
| [补充用例](../current-baseline-cases.md) | 待复验用例              |
| [需求追溯表](requirements_trace.md)      | 需求与用例的对应关系    |
| [缺陷遗留评估](defect_residual.md)       | 影响和整改安排          |
| [验收总结](acceptance_report.md)         | 结果汇总与验收结论      |

## 2. 按验收类别查阅

| 类别     | 历史用例数 | 证据目录                                               |
| -------- | ---------: | ------------------------------------------------------ |
| 功能验收 | 11         | [functional/](execution_records/functional/)           |
| 数据验收 | 13         | [data_validation/](execution_records/data_validation/) |
| 界面验收 | 5          | [interface/](execution_records/interface/)             |
| 文档验收 | 1          | [documentation/](execution_records/documentation/)     |

## 3. 验收步骤

1. 确认交付版本、人员、数据集和通过条件。
2. 按用户操作路径检查功能、数据、界面与文档，逐项对照需求。
3. 保存截图、导出文件或接口记录，登记实际结果。
4. 对失败项安排整改和复验，由负责人核实结果并签署结论。

## 4. 其他材料

- [执行证据与历次复验](execution_records/README.md)
- [人工审核记录](review/review_record.md)
- [待验证事项及对接](review/verification_handoff.md)
- [提示词归档](prompts/README.md)
- [考核说明](../docs/软件缺陷预测系统测试考核说明.md)
