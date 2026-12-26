# 12 月 26 日复验记录

**目标版本**　`main@616b497` · Windows · Python 3.12 · Node 22 · 独立 MySQL 8.0.44（evidence616）

使用临时账号、隔离库和项目原有后端。前端由 Vite 代理到本地测试服务。首次 Excel 导出因缺少 openpyxl 返回 500，补齐 openpyxl、et_xmlfile 后复测成功。截图由 Playwright 在实际浏览器中采集。

## 1. 三浏览器主流程

| 浏览器 | 登录与存储 | 清洗和训练 | 预测与解释 | 评估和退出 |
| --- | --- | --- | --- | --- |
| Chrome 159.0.8154.113 | [Chrome-口令错误](screenshots/Chrome-口令错误.png) · [Chrome-我的文件](screenshots/Chrome-我的文件.png) | [Chrome-预览](screenshots/Chrome-预览.png) · [Chrome-训练结果总览](screenshots/Chrome-训练结果总览.png) · [Chrome-已保存](screenshots/Chrome-已保存.png) | [Chrome-分页](screenshots/Chrome-分页.png) · [Chrome-解释](screenshots/Chrome-解释.png) | [Chrome-图表](screenshots/Chrome-图表.png) · [Chrome-评估保存](screenshots/Chrome-评估保存.png) · [Chrome-退出](screenshots/Chrome-退出.png) |
| Edge 159.0.4402.78 | [Edge-口令错误](screenshots/Edge-口令错误.png) · [Edge-我的文件](screenshots/Edge-我的文件.png) | [Edge-预览](screenshots/Edge-预览.png) · [Edge-训练结果总览](screenshots/Edge-训练结果总览.png) · [Edge-已保存](screenshots/Edge-已保存.png) | [Edge-分页](screenshots/Edge-分页.png) · [Edge-解释](screenshots/Edge-解释.png) | [Edge-图表](screenshots/Edge-图表.png) · [Edge-评估保存](screenshots/Edge-评估保存.png) · [Edge-退出](screenshots/Edge-退出.png) |
| Firefox 153.0 | [Firefox-口令错误](screenshots/Firefox-口令错误.png) · [Firefox-我的文件](screenshots/Firefox-我的文件.png) | [Firefox-预览](screenshots/Firefox-预览.png) · [Firefox-训练结果总览](screenshots/Firefox-训练结果总览.png) · [Firefox-已保存](screenshots/Firefox-已保存.png) | [Firefox-分页](screenshots/Firefox-分页.png) · [Firefox-解释](screenshots/Firefox-解释.png) | [Firefox-图表](screenshots/Firefox-图表.png) · [Firefox-评估保存](screenshots/Firefox-评估保存.png) · [Firefox-退出](screenshots/Firefox-退出.png) |

每个浏览器各用一个账号，上传同一份 [60 行样本](expert-60.csv)，执行缺失值清洗、训练 LR、保存模型并做预测。按提交说明对照三页展示值与 CSV，三次均为 60/60 一致。另按完整哈希核对 60 个唯一提交，结果标签与阈值一致。训练样本仅用于验证流程。

- [浏览器执行记录](浏览器执行记录.txt) · [Chrome 预测](Chrome-pred.csv) · [Edge 预测](Edge-pred.csv) · [Firefox 预测](Firefox-pred.csv)
- [Chrome 评估](Chrome-metrics.xlsx) · [Edge 评估](Edge-metrics.xlsx) · [Firefox 评估](Firefox-metrics.xlsx)
- [账号 A](screenshots/账号A.png) · [账号 B](screenshots/账号B.png) · [保存预测](screenshots/预测保存.png) · [资产回读](screenshots/资产回读.png)
- [评估历史](screenshots/评估历史.png) · [历史回读](screenshots/评估回读.png) · [错误输入](screenshots/Chrome-错误输入.png)

## 2. 固定检验集

以历史 SZZ 标签和列序适配后的 xgb_v1 为准。阈值 0.50。通过预测接口导出结果，按完整提交哈希与真实标签逐条匹配，再用页面复核。

| 样本数 | 正确预测 | 漏判 | 误判 | 准确率 | 召回率 |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 25,183 | 21,295 | 2,146 | 1,742 | 84.56% | 40.75% |

准确率达到 80% 门槛。3,622 个缺陷样本中识别出 1,476 个。结论限于本次模型、样本和阈值。

[预测截图](screenshots/固定集预测.png) · [评估截图](screenshots/固定集评估.png) · [混淆矩阵与文件哈希](accuracy.json)

## 3. 性能与外部依赖

[Locust 原始统计](../../../../system_test/performance/results/2026-12-26-616b497/load_stats.csv) · [结果截图](../../../../system_test/performance/results/2026-12-26-616b497/Locust.png)

GitHub 的公开仓库分支读取曾返回 200，改用 benjaminp/six 时返回 503 限流。Gitee 样例返回 404。公开仓库正向收集未完成。受控平台与本地 Git 的收集和定位结果见第 5 节。外部 CSV 的详情页明确提示缺少仓库来源。

[限流截图](screenshots/收集失败.png) · [Gitee 反馈](screenshots/Gitee预检.png) · [外部数据解释](screenshots/Chrome-解释.png)

## 4. 时间窗与标签复验

AT-20、AT-22 使用独立 SQLite 和真实本地 Git 提交，Gitee 平台响应由测试样本提供。全分支 61 条非合并提交，选择 2024-01-02 至 2024-03-01 后保留 60 条。窗外修复关联 A19，识别 29 条正样本。空窗和反向日期均按约定处理。CSV 与 Excel 的 21 列及标签一致。

[时间窗](screenshots/受控时间窗.png) · [结果](screenshots/受控收集.png) · [保存](screenshots/受控保存.png) · [接口记录](window.json) · [导出样本](受控收集.csv)

## 5. 仓库收集与源码核对

**检查范围**　使用独立 SQLite、本地 Git 仓库和受控 Gitee 响应。在线 GitHub 仅检查连接状态，公开平台可用性单独记录。

| 检查项 | 判定条件 | 执行结果 |
| --- | --- | --- |
| 分支和时间窗 | 可读取分支、范围与耗时，非法输入被拒绝 | main 分支共 61 条，时间窗内 60 条。非法地址、反向日期均返回 400，资产数不变 |
| 收集与保存 | 任务成功后可导出，显式保存后能复用 | 60 行、21 列，29 条正样本。CSV 与 Excel 一致，保存后用于训练 |
| 解释和定位 | 解释与模型、提交一致，文件及行号可核对 | 14 项贡献值。feature_00.py 第 1、2 行与 Git 原文逐字一致 |

[定位截图](screenshots/源码定位.png) · [复验数据与 Git 原文](收集与定位.json) · [收集结果](screenshots/受控收集.png) · [保存](screenshots/受控保存.png)

GitHub 的 pallets/itsdangerous 分支请求返回 503。服务恢复后应能读取分支并完成收集、导出和保存。本次在线请求停在分支读取阶段。

## 6. 浏览器附件

三次清洗导出逐字节一致，共用[清洗结果](Chrome-clean.csv)。预测及评估文件按浏览器单独保留。

| 浏览器 | 上传反馈 | 训练预检 | 预测预检 | 评估导出 | 刷新恢复 |
| --- | --- | --- | --- | --- | --- |
| Chrome | [错误输入](screenshots/Chrome-错误输入.png) | [训练预检](screenshots/Chrome-训练预检.png) | [预测预检](screenshots/Chrome-预测预检.png) | [导出](screenshots/Chrome-导出.png) | [刷新恢复](screenshots/Chrome-刷新恢复.png) |
| Edge | [错误输入](screenshots/Edge-错误输入.png) | [训练预检](screenshots/Edge-训练预检.png) | [预测预检](screenshots/Edge-预测预检.png) | [导出](screenshots/Edge-导出.png) | [刷新恢复](screenshots/Edge-刷新恢复.png) |
| Firefox | [错误输入](screenshots/Firefox-错误输入.png) | [训练预检](screenshots/Firefox-训练预检.png) | [预测预检](screenshots/Firefox-预测预检.png) | [导出](screenshots/Firefox-导出.png) | [刷新恢复](screenshots/Firefox-刷新恢复.png) |

[固定检验集预览](screenshots/检验集.png)

## 7. 缺陷与历史证据

ST-BUG-04 和 ST-BUG-06 的关联页面分别为重置后和首次登录。原始复验数据保留在[缺陷回归记录](../2026-12-10-defect-regression/README.md)。两张页面图说明复验状态，原始故障以记录为准。

12 月 25 日报告列出的七份日志未随仓库提交。该轮失败数沿用原记录，不能替代本次浏览器结果。AT-30 的刷新与重登截图内容相同，历史复验记录保留两次操作的说明。

## 8. 用例与历史记录

[逐条截图索引](截图索引.md) · [补充用例](../../../../current-baseline-cases.md) · [12 月 25 日复验](../../2026-12-25-current-baseline/复验记录.md)
