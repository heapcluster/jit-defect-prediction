# 2026-12-24 复验记录

目标提交 9331701fd86929921143bce7f7d29f9e57cf5cff。从 Git 导出源码，使用本机已有前端依赖及独立 MySQL，自动化与业务流程分库。临时后端补入 openpyxl 和 et_xmlfile 后重新验证 Excel 导出。

- 后端 33 项、前端 6 项通过，生产构建成功。
- 60 行样本完成清洗、训练、预测及评估。清洗 CSV 和 Excel 均可导出。并发启动第二个训练任务返回 429，取消首个任务后查询结果返回 409。旧脚本去重参数与目标契约不同，改用缺失值清洗。评估 AP 回读差约 1.1×10⁻¹⁶，采用 10⁻⁶ 容差。Excel 首次缺依赖后复测成功。越权导出第一次缺文件名返回 400，补齐文件名后返回 404。
- 采集 的合法仓库预检返回 50301，平台提示 1549 秒后重试。
- 九张页面截图覆盖 Chrome、Edge、Firefox。首次 Firefox 等待超时，复跑成功。
- [Locust](load_stats.csv) 10 用户、40 秒，787 次请求含 20 次会话操作，失败 0，吞吐量 19.60 次/秒。数据集列表、评估历史、预测分页 p95 分别为 29、31、35 毫秒。
- 固定检验集 25183 条，历史 SZZ 标签，xgb_v1 列序适配模型，阈值 0.5。按哈希核对 TN 19819、FN 2146、FP 1742、TP 1476。准确率 84.56%，召回率约 40.75%。输入及模型 SHA-256 与历史 AT-15 复算记录一致。
- 错误口令和注销后复用旧会话均返回 40101。跨账号删除数据集、模型和评估记录均返回 40401。
- [系统和验收用例](../../../../current-baseline-cases.md)

## 页面截图

- Chrome　[存储](Chrome-storage.png) · [预测](Chrome-predict.png) · [评估](Chrome-evaluate.png)
- Edge　[存储](Edge-storage.png) · [预测](Edge-predict.png) · [评估](Edge-evaluate.png)
- Firefox　[存储](Firefox-storage.png) · [预测](Firefox-predict.png) · [评估](Firefox-evaluate.png)

## 评估图表与导出

- [ROC](evaluation-roc.png) · [PR](evaluation-pr.png) · [混淆矩阵](evaluation-confusion.png) · [指标柱状图](evaluation-bar.png)
- [指标 CSV](metrics.csv) · [指标 Excel](metrics.xlsx) · [清洗结果](clean.csv) · [预测结果](prediction.csv) · [输入样本](expert-60.csv) · [负载变化](load_stats_history.csv)
