# 集成测试提示词归档：前后端契约

## 生成目标

验证前端调用的每个接口后端都有，且响应结构对得上。

## 提示词（原文）

> 请阅读 `frontend/src/api/` 下所有 js 文件、`frontend/src/api/http.js` 和后端各 API 文件，写 pytest 用例：
>
> 1. 从前端请求封装里提取所有接口路径，逐个检查后端有没有对应路由；
> 2. 检查后端所有接口是否都被前端用到（健康检查除外）；
> 3. 用真实请求验证成功信封 `code=0` 加 `data`、失败信封有 code 和 message、401 固定错误码；
> 4. 检查前端源码确实依赖风险分数、预测标签、阈值、items 这些字段。
>
> 每个用例前标注 `[AI生成]`，输出 `test_integration_frontend_contract.py`。

## 传给 AI 的材料

- `frontend/src/api/*.js`、`http.js`
- `frontend/src/` 下的 js 和 vue 文件
- `backend/app/api/*.py`

## 人工审核与修改记录

审核结果：修改后采纳。57 条里 56 条原样保留，1 条改过。

改的是路由集合的取法：这套 FastAPI 的 `app.routes` 是懒加载的，直接读会拿到空列表，得从各模块的路由对象里取；而且路由路径里已经带了模块前缀，不能再拼一次。另外前端业务字段散落在 vue 文件里，只扫 js 会漏掉，也一起改了。

没有弃用的用例。详细过程见 `../review_record.md`。
