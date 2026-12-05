# 主分支复验记录

**2026-12-04，main@02964b1**。使用独立数据库下的当前主分支后端、与主分支业务代码相同的 Vue 前端和真实 Chrome。旧版证据保留在当轮执行记录中。

| 事项 | 当前主分支实测 | 后续 |
| --- | --- | --- |
| AT-03 显式保存 | 浏览器预览和下载后仍有 2 项资产，显式保存后变为 3 项。存储页可查看新资产，回读来源为 upload、特征版本为 kamei14-v2，共 60 行。 | 已更新验收用例。 |
| AT-06 数据来源 | 源数据集与派生结果各 60 行，源资产仍在存储列表，派生资产记录了父数据集 ID。 | 已更新用例。 |
| AT-20 时间窗 | 用 attrs 已缓存的固定快照读取 79 个历史缺陷 issue。空窗 0、两个单边窗 470 和 1220、双边窗 378，与 Git 逐项计数一致。日期倒置返回 40001。 | 补跨窗修复打标、目标环境首次连接。 |
| AT-27 预测输入 | 无标签专家数据从上传到页面预览走通，共 60 行，七列预览、23 列导出，错列序拒绝并返回 42201。 | 已和之前的阈值、批量导出及跨线拒绝证据合并。 |
| AT-28 预测解释 | 同一专家线决策树下，SHAP 和置换重要性各显示 14 项贡献。LIME 请求也返回成功并显示回退提示。 | 旧任务的布尔文本产物及完整 LIME 环境待核对。旧版三次 500 和人工草稿恢复记录已保留。 |
| ST-N03 上传上限 | 以隔离账号上传 100 MiB 加 1 字节的 CSV，返回 HTTP 413 / 41301，资产数不变。 | 已补齐该项边界。 |
| ST-BUG-01 去重 | 原 61 行样本仍在进度 0 时失败，提示提交哈希重复。 | 保留 ST-25、AT-07、AT-24 的失败状态。 |

- [数据来源截图](execution_records/2026-12-04-release/AT-06-源与派生.png)
- [无标签输入](execution_records/2026-12-04-release/AT-27-无标签输入.png) · [预测结果](execution_records/2026-12-04-release/AT-27-无标签结果.png)
- [SHAP](execution_records/2026-12-04-release/AT-28-shap.png) · [LIME 回退提示](execution_records/2026-12-04-release/AT-28-lime.png) · [置换重要性](execution_records/2026-12-04-release/AT-28-permutation.png)
- [后端复跑记录](execution_records/2026-12-04-release/backend-recheck.json) · [浏览器运行记录](execution_records/2026-12-04-release/release-ui.json) · [时间窗与 Git 对照](execution_records/2026-12-04-release/collection-windows.json)

- [显式保存截图](execution_records/2026-12-04-release/AT-03-显式保存.png) · [资产操作记录](execution_records/2026-12-04-release/release-asset.json) · [上传限制记录](execution_records/2026-12-04-release/release-upload-limit.json)
