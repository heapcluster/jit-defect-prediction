# 提示词：生成前端纯函数单元测试

## 基本信息
- 使用工具：CodeBuddy（Claude Opus 6）
- 使用日期：2026-12-01
- 关联测试文件：`tests/format.test.mjs`

## 提示词原文
请为 `frontend/src/utils/format.js` 中的纯函数编写单元测试，覆盖正常、边界、异常输入。

测试函数：`statusType`、`formatTime`、`formatPercent`、`formatNumber`、`maskHash`、`shortId`、`errorDetailText`、`humanError`。

约束：
1. 只测试纯函数，不渲染组件、不访问浏览器 API、不发起网络请求。
2. 使用 Node 内置测试运行器（`node:test` + `node:assert/strict`），使 `test/unit_test` 目录可独立运行，不依赖前端 Vitest 配置。
3. 每条用例前标注 AI 来源；文件头按考核说明给出来源比例。
4. 断言应针对真实输出字符串与分支映射，禁止无意义断言。

## 大模型输出摘要
生成了 9 条测试，覆盖百分比/数字格式化、时间格式回退、哈希截断、ID 缩写、状态映射和错误详情文案。

## 人工审核与修改记录
- 审核结果：修改后采纳（2026-12-03 逐条对照 `format.js` 复核，9 条全部通过）
- 修改内容：
  - `maskHash` 补截断边界：源码判定为 `hash.length > head + 4`，head=8 时 12 位不截断、13 位截断，原用例只测了 40 位与 3 位两个远离边界的点。
  - 其余用例核对通过：时间格式化正则与本地时区无关、`errorDetailText` 的"第 N 列/非法行号/重复提交"三类文案与拼接格式、`statusType` 全部分支、空值回落 `—`。
- 弃用原因：无。
- 详见：`../review_record.md` 第 3.8 节、问题清单 R-09。
