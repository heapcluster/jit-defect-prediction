# data-collection-and-szz-labeling — 任务清单

> 已归档。现行设计与验收见[文档索引](../../../../docs/index.md)。

> 提案：[proposal.md](proposal.md) ｜ 设计决策：[design.md](design.md) ｜ 规格：[commit-collection](specs/commit-collection/spec.md)、[labeled-dataset](specs/labeled-dataset/spec.md)、[szz-labeling](specs/szz-labeling/spec.md)
> 负责人：蒋励 ｜ 创建：2026-09-16
> 关联需求：飞书周报 2026-09-11 任务 3、6（采集与打标）
> 状态：已归档，原清单未单列验收结论

## 1. 仓库与版本固定

- [x] 1.1 克隆 ActiveMQ 并固定到 `activemq-5.18.7`（只取该线），记录 `git rev-parse HEAD` 的完整哈希
      —— HEAD `7c03f67d46ae290ca49d549215277ab384c2bb8a`，附注标签对象 `3d1f921d…`
- [x] 1.2 把固定方式、版本号、完整哈希、固定日期回填进 `docs/data-pipeline.md` 第 2 节登记表
- [x] 1.3 确认 `data_model/data/`、`models/`、`artifacts/` 均被忽略规则排除；`git status --short` 中不出现任何数据产物
      —— 实测 `git status --short` 无 `data_model/data/` 项；`reports/` 为可入库产物

## 2. 提交采集

- [x] 2.1 写 `01_extract_commits.py`：按 `docs/contracts/data-fields.md` 表一抽字段，过滤父提交数大于 1 的合并提交
- [x] 2.2 提交时间统一换算为 UTC；仓库首个提交的 `parent_hash` 留空且不中断流程
      —— 实测 11,050 条中恰有 1 条 `parent_hash` 为空（根提交 `40a7d3b6…`，2005-12-12）
- [x] 2.3 提交清单落 `data_model/data/`，并打印提交总数与时间跨度
      —— 全量 11,050 条，2005-12-12 ~ 2025-03-13
- [x] 2.4 列名逐字比对契约表一，列出任何缺列、改名或自造列，闭环后再往下走
      —— 实测缺列 0、多列 0（契约表一的 `id` 由数据库自增，CSV 不落）
- [x] 2.5 边界验证：构造提交总数为 0 的场景，确认流程失败退出而不是继续进入打标
      —— `--since 2030-01-01` 实测 exit 4，报「抽取结果为 0 条提交，终止」

## 3. SZZ 打标

- [x] 3.1 先跑现成打标库路线（`label_method = szz`），实测是否可用；不可用则登记结论并转 3.2
      —— **PySZZ 不在 PyPI（404），不可用**；按兜底策略转自研，结论登记进 `docs/data-pipeline.md` 第 7 节
- [x] 3.2 写自研简化版打标（`label_method = szz_lite`）
      —— `02_szz_labeling.py` 同时实现 `szz`（自研标准行级回溯）与 `szz_lite`（文件级回溯）
- [x] 3.3 把修缺陷提交的判据（缺陷编号 **且** 修复语义双命中）成文写进 `docs/data-pipeline.md`
      —— 修复语义的匹配口径为**词首边界** `\b(fix|bug|patch)`：无边界子串会误收 122 条假阳性（`dispatch` 83 / `debug` 17 / `prefix` 9，其余同类 13；三族 109 + 13 = 共 122，无一条真修复），严格词表会漏掉 fixe / fixinng / patchh 这类拼错的真修复。三项外沿登记为 6,042 / 2,417 / 1,939（口径论证见 `design.md` D4）
- [x] 3.4 回溯：对修复提交定位引入缺陷的提交，命中者记 `is_bug_inducing = 1` 并写 `bug_fix_hash`
- [x] 3.5 回溯失败的修复提交单独留档，**不计入负样本**，数量计入统计
- [x] 3.6 复现性验证：连续执行两次，两份标签按 `commit_hash` 排序后逐行一致
      —— 实测 `--labeled-at` 钉时间后连跑两次，两套方法均**逐字节一致**
- [x] 3.7 抽样人工复核不少于 30 条修复提交识别结果，给出漏判/误判率
      —— 抽样名单已由 `04_build_dataset.py --review-sample 30` 产出（`reports/labeling_review_sample.md`，A 组查误判 / B 组查漏判）；
         复核由**苏哲勋（infra 线，非打标作者）**于 2026-09-18 完成，逐条结论落回该文件：
         **误判率 6.7%（2/30）、漏判率 6.7%（2/30）**；另有 A 组 1 条、B 组 7 条边界情形与 B 组 2 条信息不足，
         单列不计入（宽口径为 10.0% / 30.0%）。漏判两条均为**词表覆盖**问题（`resolve` 不属于 fix/bug/patch 的任何词形变化、
         `fis for:` 拼错到词首不成立），修法见该文件末节建议
- [x] 3.8 两套方法的分歧清单可出具（差异条数 + 抽样对照）
      —— `reports/szz_labeling_stats.md` 内含「两套方法对照」表（都判正 / 仅 A / 仅 B / 分歧率）

## 4. 样本集与统计

- [x] 4.1 写 `04_build_dataset.py`：按 `commit_hash` 汇总提交清单、标签与特征，产出样本集
- [x] 4.2 断言不存在「有标签却缺样本」与「有样本却缺标签」的行
      —— 断言 A（标签 ⊆ 提交清单）、断言 B（标签 ⊆ 特征表）任一失败即 exit 4，不产出样本集
- [x] 4.3 打印七项统计并落 `data_model/reports/` 下的统计表
- [x] 4.4 核对正样本比例是否落在合理区间；若落入 40%–60%，先排查判据再继续
      —— 全量实测 `szz` **38.98%**（正 4,246 / 负 6,647）、`szz_lite` **27.74%**（正 3,018 / 负 7,862），均在判据区间 40%–60% 之外。比例贴近下沿而非文献常见的个位数，原因是标准行级 SZZ 不做二次过滤、且一条修复提交可同时指控多个引入方（实测平均 1.76 个），故**正样本数大于修复提交数属正常**（见 `design.md` D5）
- [x] 4.5 确认样本集不含任何切分列或切分文件（切分属下游 change）
      —— 04 内置列名黑名单校验，命中即失败

## 5. 文档回填与交付

- [x] 5.1 `docs/data-pipeline.md` 回填：第 4 节脚本路径、第 5 节复现命令、第 7 节待定项结清
      —— 第 6 节统计数字待全量运行结束后回填
- [x] 5.2 `data_model/README.md` 的五步链路表补上实际脚本名
- [x] 5.3 提交 PR 并在描述里写明关联 change id `data-collection-and-szz-labeling`；由非作者审阅后合入
      —— change 随 PR #1 进 `main`；复核收口 PR #34（逐条抽样结论）由非作者**蒋励** APPROVED 后 Squash 合入（`beae363`），本条闭环
- [x] 5.4 回飞书看板更新任务状态
      —— ✅ 2026-10-09 蒋励已在飞书看板将「数据采集与 SZZ 打标」相关任务行更新为真实状态
         （抽样复核误判率/漏判率 6.7%、正样本比例 szz 38.98% / szz_lite 27.74% 等已随 reports/ 落库），
         本仓库勾选随看板状态同步完成，change 的 tasks 全勾。

## 6. 契约回改（本轮实测发现的缺口，须走契约变更流程）

> 这四条都是「契约里没写清、实现必须先作主」的地方。不补进契约，下一轮换人实现就会跑出不同的数。
> 前三条的实测证据见 `reports/feature_stats.md` 的专节。

- [x] 6.1 `docs/contracts/feature-columns.md` 第四节补写 `rexp` 的衰减公式
      —— 现只写「按时间衰减加权」。实现取值：`Σ count(n)/(n+1)`，`n` = 距本次提交的整年数（Kamei 原文口径）。**已于契约二 v1.0 完成**（见该契约变更日志）
- [x] 6.2 `docs/contracts/feature-columns.md` 第三节把 `ns/nd/nf/la/ld/lt` 的类型由 INT 改为 DECIMAL/DOUBLE
      —— 与第四节「全部取对数」自相矛盾：取完对数必为小数，不能同时成立。**已于契约二 v1.0 完成**（见该契约变更日志）
- [x] 6.3 `docs/contracts/feature-columns.md` 第四节说明 `ln(x)` 与「0 值记 0」在 0 附近不连续
      —— 建议 v2 统一为 `ln(1+x)` 通算并升 `feature_version`；实测 `la` 有 7 条记 0、其余最小 −7.43。**已于契约二 v1.0 登记**（见该契约变更日志），v1 不改以保持已有特征可比
- [x] 6.4 `docs/contracts/feature-columns.md` 第四节写明 `nuc` 的聚合方式
      —— 实现取「按文件分别计数再求和」（依据：第四节把 `nuc` 除以 `nf`；原文表述为 count of commits per specific file）。`ndev` 数的是人、取并集，两者故意不对称。**已于契约二 v1.0 完成**（见该契约变更日志）
- [x] 6.5 `docs/contracts/data-fields.md` 表二去掉 `szz` 后的「（PySZZ）」括注
      —— PR #6 已于 2026-09-18 合入 `main`：表二该行现为「szz（标准行级 SZZ，自研实现）」，「（PySZZ）」仅存变更日志与脚注两处解释性引用。取值仍在契约枚举 `{szz, szz_lite}` 内，只改说明文字、不改枚举，未触发版本升级
- [x] 6.6 `docs/contracts/data-fields.md` 的 ER 图把 `ns`/`nd`/`nf` 由 INT 改为 DECIMAL
      —— 与 6.2 同一处矛盾的另一半：契约二改 DECIMAL 后，契约一 ER 图若仍是 INT，后端照图建表会出现「数据线落小数、后端建 INT 列」。**由本 PR 一并修改**（为修同一处自相矛盾而必须动的同一文件，不属夹带）

---

## 测试与验证

> 2026-10-13 回溯补录。

> 本节由 2026-10-13 课堂反馈后统一补录，**按实际已发生的验证写实**，未做的一律进 §5 缺口，不倒填。
> 分层口径见 `docs/common/test-strategy.md`；模板见 `docs/common/openspec-task-template.md`。

### 1. 单元测试

> 蒋励
| 项 | 内容 |
|---|---|
| 覆盖对象 | SZZ 打标判据（`is_fix_commit`）、diff 解析（`parse_old_ranges`）、区间合并（`merge_ranges`）、blame 缓存键（`blame_cache_key`）；时间序切分（`split_index` / `sort_key` / `validate_split` / `parse_ts`） |
| 测试文件 | `data_model/tests/test_szz_labeling.py`（34 条）、`data_model/tests/test_split_dataset.py`（17 条） |
| 用例数与结果 | **51 条全通过**（2026-10-13 补齐，含在数据线 59 条内） |
| 复现命令 | `cd data_model && python -m pytest -q` |
| 正向用例 | `test_命中编号与修复词时判为修复提交` —— `AMQ-8123 fix NPE in broker` → True；`test_解析出旧侧行区间` —— 标准 `-U0` diff → `{A.java: [(10,3),(40,1)]}` |
| 异常 / 边界用例 | `test_同词内嵌不得命中词首边界` —— `improve dispatch throughput` / `add debug logging` / `prefix-based routing` → False（子串匹配会误收这 122 条假阳性）；`test_拼写错误的真修复必须收` —— `fixe` / `fixinng` → True；`test_纯新增行数为零不收录`；`test_时间序被破坏被拦住`；`test_同秒边界严格大于` |

> **2026-10-13 补齐说明**：本 change 归档时（Sprint 0）**没有单元测试**，验证方式是跑全链路 + 出示九份统计报告。2026-10-13 课堂反馈「缺少测试」后，由蒋励按「谁写代码谁写单测」补齐上述 51 条，只覆盖纯函数、不依赖 git 与仓库数据。

### 2. 集成测试

> 数据线内部端到端
| 项 | 内容 |
|---|---|
| 集成范围 | 01 抽取 → 02 SZZ 打标 → 03 特征 → 04 样本 → 05 切分 的产物衔接 |
| 测试文件 | 无独立集成测试套件；以**九份统计报告**作证据 |
| 用例数与结果 | 9 份报告齐备 |
| 复现命令 | 按 `docs/model/data-pipeline.md` 的顺序执行 01→05，再比对 `data_model/reports/*.md` |
| 关键断言 | 两套 SZZ（`szz` 标准行级 / `szz_lite` 文件级）差异**量化并出示**，不静默取其一；样本集行数、正负比例、时间序边界与报告一致 |

### 3. 验收测试

> 交付时
| 项 | 内容 |
|---|---|
| 验收依据 | `specs/commit-collection/spec.md`、`specs/szz-labeling/spec.md`、`specs/labeled-dataset/spec.md` 的 SHALL/MUST 与 Scenario |
| 用例数与结果 | 打标判据外沿数字、两套方法对照表、样本统计三项均有报告 |
| 证据归档 | `data_model/reports/`（含 `dataset_stats.md`） |

### 4. 非功能验证

| 维度 | 是否触及 | 证据 |
|---|---|---|
| 性能 | 否 | 数据线为离线批处理，无在线性能要求 |
| 安全 | 否 | 不碰接口与密钥 |
| 可靠 | 是 | 仓库版本固定（`activemq-5.18.7`）+ 全链路可按文档复现 |
| 易用 | 否 | —— |

### 5. 已知缺口与后续计划

| 缺口 | 原因 | 归属 | 计划时间 |
|---|---|---|---|
| **无单元测试**（01–05 全部） | Sprint 0 以「跑通 + 出报告」为验收，未建测试 | 蒋励 | Sprint 2（优先补 SZZ 判据与特征口径两条） |
| 无自动化回归，改判据只能靠重跑全链路肉眼比对 | 同上 | 蒋励 | Sprint 2 |
