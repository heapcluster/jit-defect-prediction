# 集成测试报告

测试日期：2026-12-04。对象：后端全部 HTTP 接口 + 前后端调用契约。

## 一、结果概览

| 项 | 值 |
|---|---|
| 用例总数 | 161 |
| 通过 | 161 |
| 失败 / 跳过 | 0 / 0 |
| 单轮耗时 | 约 42 秒 |
| 接口覆盖 | 59 个对外端点，全部被用例或契约检查覆盖 |
| 场景覆盖 | 正常、参数缺失、参数非法、边界值、越权、并发 |
| 业务断言 | 风险分数范围、阈值判定、评估指标、图表文件、落库结果逐条核对 |

## 二、接口覆盖清单

| 模块 | 端点 | 主要场景 |
|---|---|---|
| 系统 | `GET /api/health` | 正常返回信封 |
| 认证 | `POST /api/auth/login`、`POST /api/auth/logout`、`GET /api/auth/me` | 登录成功、密码错、缺字段、退出后失效、未登录访问 |
| 任务 | `GET /api/jobs/{id}`、`POST /api/jobs/{id}/cancel` | 状态查询、取消、任务不存在 |
| 数据集 | `GET/POST /api/datasets`、`GET/DELETE /api/datasets/{id}` | 列表、搜索、分页、详情、保存、删除、越权 |
| 存储 | `GET /api/storage/files`、`GET /api/storage/files/{id}/download`、`DELETE /api/models/{name}` | 筛选、下载失败、删除模型 |
| 配置与页面 | `GET/PUT /api/config`、`GET/PUT/DELETE /api/page-state/{page}`、`GET /api/algorithms` | 读写、非法配置、进度往返、算法筛选 |
| 清洗 | `POST /api/clean/import`、`POST /api/clean/run`、`GET /api/clean/results/{id}/steps`、`/rows`、`/export` | 上传、任务成功、步骤、分页、导出格式、越权 |
| 采集 | `GET /api/collect/branches`、`POST /api/collect/precheck`、`POST /api/collect/run`、`GET /api/collect/results/{id}/rows`、`/export` | 分支、预检、未预检拦截、结果、CSV/Excel 导出 |
| 训练 | `POST /api/train/import`、`/precheck`、`/run`、`/save`、`GET /api/train/results/{id}`、`/outputs/{id}/{name}`、`/test-set/export` | 上传、预检、真实训练、模型产物、导出、保存、越权 |
| 预测 | `POST /api/predict/import`、`/precheck`、`/import-model`、`/save-model`、`/run`、`/save`、`/explain`、`/localize`、`GET /api/predict/results/{id}/rows`、`/export`、`/commits/{hash}` | 上传数据与模型、预检、推理、阈值判定、落库、详情、解释与定位前置条件 |
| 评估 | `POST /api/evaluate/import`、`/precheck`、`/run`、`/save`、`GET /api/evaluate/results/{id}`、`/export`、`/figures/{type}`、`/history`、`/history/{id}`、`/history/{id}/figures/{type}`、`/history/{id}/export`、`DELETE /api/evaluate/history/{id}` | 上传、预检、指标、PNG 图表、导出、历史增删改查、越权 |

前端契约部分单独检查了 57 个请求路径：前端用到的后端都有，后端接口也都用上了（健康检查除外）。

## 三、跑不过的地方和怎么处理的

这些都是测试过程中真实遇到的，已逐条核对并改正：

| 现象 | 原因 | 处理 |
|---|---|---|
| 登录少传密码报 400 不是 422 | 接口自己做了参数校验 | 按真实返回码改断言 |
| 当前用户返回是平铺的 | 不是嵌套结构 | 改正断言 |
| 配置传空内容正常返回 | 接口允许空更新 | 改正断言 |
| 页面进度读写对不上 | 没存时返回空、写入返回更新时间 | 按真实响应结构改断言 |
| 清洗非法数据源不是同步报错 | 先受理任务，后台再失败 | 改成查任务状态 |
| 训练只给 4 条样本被拒 | 切分后验证集只有一条、正负不全 | 补到 20 条 |
| 非数字阈值报 400 | 接口统一走业务错误码 | 改正断言 |
| 解释/定位接口报 409 | 没有代码仓库，前置条件不足 | 确认为正确契约 |
| 评估预检拒绝普通数据集 | 只接受预测结果数据集 | 改正断言 |
| 采集预检漏掉非法模式校验 | 假实现没带校验逻辑 | 在假实现里补上 |
| Excel 导出报缺依赖 | 环境没装 openpyxl | 安装依赖 |
| 前端路由集合取不到 | 路由懒加载，路径已带前缀 | 从各模块路由对象取，不再拼前缀 |
| 并发读报 SQLite 连接错误 | 共享内存连接不是线程安全的 | 换成临时文件库 |

没有发现后端接口的 Bug；上面都是测试代码或测试环境的问题。

## 四、用例来源比例

| 来源 | 条数 | 占比 |
|---|---:|---:|
| AI 生成后原样保留 | 143 | 88.8% |
| AI 生成后人工改过 | 13 | 8.1% |
| 人工新写 | 5 | 3.1% |

人工新写的 5 条：12 个并发读请求、8 个并发查任务、阈值取 0 和 1、中文文件名导出、删除模型接口。

## 五、怎么复现

```powershell
cd d:/Study-doc/homework/software-test
python -m pytest -c test/integration_test/pytest.ini test/integration_test
```

前置条件：装好 `python-multipart` 和 `openpyxl`。不需要 MySQL、不需要真实 Git 仓库、不需要启动前端和后端服务。

Postman 用例集在 `postman/api_collection.json`，56 条请求，按模块分了 9 组，每条请求都写了来源标注，可用于手工复查和演示。

## 六、前后端联调截图

浏览器走查截图在 `screenshots/`，共 4 张：

| 文件 | 内容 |
|---|---|
| `01_prediction_result.png` | 数据存储页展示已保存的预测结果数据集详情 |
| `02_prediction_table.png` | 模型预测页按阈值 0.50 得到 4 行结果，显示真实标签、预测概率和预测结果 |
| `03_evaluation_charts.png` | 历史评估详情展示 6 项指标以及 ROC 曲线、混淆矩阵、指标柱状图 |
| `04_login_redirect.png` | 退出后访问受保护页面，跳转到 `/login?redirect=/predict` |

详细核对说明见 `frontend_contract/contract_check.md`。这些截图是人工浏览器走查采集的，不随自动化测试重新生成。
