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
- 审核结果：修改后采纳。9 条全部通过。
- 改了什么：哈希缩写原来只测了很长和很短两种，补了刚好能截和刚好截不住的分界——12 位不动、13 位才截断。其余用例逐个核过，时间格式、错误提示文案、空值回落都成立。
- 没有弃用的用例。详细过程见 `../review_record.md`。
