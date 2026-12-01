# 知识入口

先读 `.dev/PROJECT.md` 明确权威边界，再按本表进入。

## 规格

| 我想了解 | 文档 |
| --- | --- |
| 产品定位、用户、能力全景与能力边界 | `.dev/product/01-产品定位与能力全景.md` |
| 每日分析、大盘复盘、决策报告的可见行为与验收 | `.dev/product/02-每日分析与决策报告.md` |
| Web 工作台、桌面端、Bot、CLI/API 入口的可见行为与验收 | `.dev/product/03-工作台与多入口.md` |
| 分层架构、调用链、状态归属、并发与降级 | `.dev/technical/01-总体架构.md` |
| API/Schema/存储/报告/通知契约 | `.dev/technical/02-契约与数据模型.md` |
| 运行模式、调度、部署、验证命令 | `.dev/technical/03-运行部署与验证.md` |

## 待办与过程

| 内容 | 位置 |
| --- | --- |
| 待办条目与设计切片 | `.dev/backlog.md`（用 `backlog` 工具读写） |
| 当前任务计划、报告、证据 | `.dev/work/<taskId>/` |

## 既有专题文档（细节真源）

| 主题 | 文档 |
| --- | --- |
| 完整配置与部署 | `docs/full-guide.md` |
| 市场与数据源边界 | `docs/market-support.md`、`docs/data-source-stability.md` |
| LLM 渠道 | `docs/LLM_CONFIG_GUIDE.md`、`docs/llm-providers.md` |
| 通知渠道 | `docs/notifications.md` |
| 告警中心 | `docs/alerts.md` |
| 决策信号 | `docs/decision-signals.md` |
| 研究产物 | `docs/research-artifact.md` |
| 分析上下文包 | `docs/analysis-context-pack.md` |
| 选股引擎 | `docs/screening-engine.md` |
| 个股研究聚合 API | `docs/stock-profile-api.md` |
| 资讯源 | `docs/intelligence-sources.md` |
| Bot 命令 | `docs/bot-command.md`、`docs/bot/` |
| Agent 轨迹评估 | `docs/agent-trajectory-eval.md`、`docs/agent-stream-events.md` |
| API 静态规格 | `docs/architecture/api_spec.json` |
| 变更记录 | `docs/CHANGELOG.md` |
| 版本发布 | GitHub Releases |

## 说明

- `docs/` 是既有专题文档的唯一真源；`.dev/` 不重复其细节，只收敛规格与契约结论并引用。
- 新增能力时先更新 `.dev/product/` 的可见行为与验收，再更新 `.dev/technical/` 契约，最后同步 `docs/` 与 `docs/CHANGELOG.md`。
