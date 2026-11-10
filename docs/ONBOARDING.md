# daily_stock_analysis 新人上手指南

基于知识图谱（commit `ce364e4`）生成，帮助你在 1–2 天内建立整体心智模型。

---

## 项目概览

| 项 | 内容 |
|---|---|
| **名称** | daily_stock_analysis |
| **定位** | 基于 AI 大模型的多市场自选股智能分析系统；每日自动分析，并通过企业微信 / 飞书 / Telegram 等推送「决策仪表盘」 |
| **主语言** | Python、TypeScript |
| **核心框架** | FastAPI、uvicorn、SQLAlchemy、React、Vite、Zustand、Tailwind CSS、Docker、GitHub Actions |

**三条主路径：**

1. **CLI / Actions 日更**：取数 → 分析流水线 → 通知推送
2. **Web / 桌面工作台**：FastAPI + React 仪表盘，手动触发分析、看报告、管配置
3. **Bot / Agent 问股**：IM 命令或策略 Agent，多轮问答与技能编排

---

## 架构分层

| 层 | 规模 | 职责 |
|---|---|---|
| **API 层** | 43 | FastAPI 路由、中间件、REST 面 |
| **核心服务层** | 232 | Agent / LLM / 流水线 / 选股 / 通知编排（业务主干） |
| **数据提供层** | 35 | 多市场行情与基本面适配器 |
| **前端应用层** | 199 | React 仪表盘 + Electron 桌面壳 |
| **Bot 消息层** | 22 | 飞书 / 企微 / Telegram 等命令与通道 |
| **策略与模板层** | 30 | YAML 策略 skill + Jinja2 报告模板 |
| **测试与评估层** | 118 | 前端单测 / E2E、Agent 轨迹评估 |
| **基础设施与 CI/CD** | 18 | Docker、每日分析 Actions |
| **配置层** | 19 | `.env`、Vite、工程配置 |
| **文档层** | 20 | README、协作与 Agent 指南 |

**推荐阅读顺序：** 文档 → 入口/配置 → API → 数据层 → `pipeline`/`analyzer` → Agent → 前端 / Bot → 通知 → Docker/Actions。

---

## 关键概念

1. **配置单例（`src/config.py`）**  
   高扇入：环境变量 → LLM 通道、数据源、通知、选股开关。改行为先查 `.env.example`。

2. **数据适配器模式（`data_provider/`）**  
   `base.py` 定契约，AkShare / YFinance / Tushare / TickFlow 等可插拔；上层流水线不感知具体源。

3. **分析主流水线（`src/core/pipeline.py` + `src/analyzer.py`）**  
   取数 → Agent/LLM → 护栏 → 信号落库 → 通知。API / Bot / Actions 最终都汇到这里。

4. **多智能体 + Skill YAML**  
   `orchestrator` 分阶段调度；策略在 `strategies/*.yaml`，换策略多半改配置而非改 Python。

5. **多入口、同一后端**  
   `main.py` / `server.py` / `webui.py`、Electron、Bot、GitHub Actions 共用 `api` + `src` 服务层。

6. **结构化协议优于散落文本**  
   `src/agent/protocols.py` 的 Signal / Context / Opinion 等保证阶段间可组合、可落库、可复盘。

---

## 引导导览（14 步）

1. **项目概览** — `README.md`：能力边界与快速开始
2. **启动入口** — `main.py`、`server.py`、`webui.py`
3. **全局配置** — `src/config.py`、`.env.example`
4. **FastAPI 骨架** — `api/app.py`、`api/v1/router.py`
5. **分析 REST** — `api/v1/endpoints/analysis.py`
6. **数据提供层** — `data_provider/base.py`、包入口
7. **分析主流水线** — `src/core/pipeline.py`、`src/analyzer.py`
8. **Agent 编排** — `orchestrator.py`、`executor.py`、`protocols.py`
9. **SQLite 持久化** — `src/storage.py`
10. **策略 YAML** — `strategies/README.md`、示例策略
11. **前端仪表盘** — `App.tsx`、`HomePage.tsx`、`api/index.ts`
12. **Bot 消息层** — `bot/handler.py`、`bot/models.py`
13. **多通道通知** — `notification.py`、`notification_sender/`
14. **容器与日更** — `docker/*`、`.github/workflows/00-daily-analysis.yml`

本地建议：先跑通一次「配置 → 单票分析 → Web 看报告 →（可选）推送」。

---

## 文件地图（按层摘关键）

### API 层

| 文件 | 作用 |
|---|---|
| `main.py` | 后端主入口，组装应用与启动 |
| `api/app.py` | FastAPI 工厂：中间件、路由、静态资源、生命周期 |
| `api/v1/endpoints/analysis.py` | 分析任务创建 / 查询 / 流式结果 |
| `api/v1/endpoints/{agent,portfolio,alerts,auth}.py` | Agent、持仓、预警、鉴权 |

### 核心服务层

| 文件 | 作用 |
|---|---|
| `src/config.py` | 全局 Config 单例 |
| `src/core/pipeline.py` | 分析编排主干 |
| `src/analyzer.py` | LLM 分析器与报告/决策稳定化 |
| `src/agent/orchestrator.py` | 多智能体分阶段调度 |
| `src/agent/executor.py` | 单 Agent 工具循环 |
| `src/services/screening/pipeline.py` | 筛股流水线 |
| `src/storage.py` | SQLite / ORM 与 DatabaseManager |

### 数据提供层

| 文件 | 作用 |
|---|---|
| `data_provider/base.py` | Fetcher 基类与归一化 |
| `data_provider/*_fetcher.py` | 各行情源适配（AkShare、BaoStock、Futu、Longbridge 等） |
| `data_provider/fundamental_adapter.py` | 基本面字段统一 |

### 前端应用层

| 文件 | 作用 |
|---|---|
| `apps/dsa-web/src/App.tsx` | 根组件：Auth、语言、路由 |
| `apps/dsa-web/src/pages/HomePage.tsx` | 自选股工作区与分析入口 |
| `apps/dsa-web/src/api/*.ts` | 后端 API 客户端（决策信号、筛选、系统配置等） |
| `apps/dsa-desktop/main.js` | Electron：拉起本地后端与窗口 |

### Bot / 策略 / 部署

| 文件 | 作用 |
|---|---|
| `bot/handler.py` | 消息入口与命令分发 |
| `bot/commands/{analyze,ask,batch}.py` | 分析 / 问答 / 批量命令 |
| `strategies/*.yaml` + `templates/*.j2` | 策略 skill 与报告模板 |
| `docker/Dockerfile`、`docker-compose.yml` | 镜像与 analyzer/server 服务 |
| `.github/workflows/00-daily-analysis.yml` | 工作日定时日更分析 |

---

## 复杂度热点（宜后读、改前先测）

以下文件在图谱中标为 `complex`，耦合或状态机较重，建议在走完导览主干后再深入：

| 区域 | 代表文件 | 为何要小心 |
|---|---|---|
| Agent 编排 | `orchestrator.py`、`executor.py`、`protocols.py` | 阶段调度、协议与工具循环交叉 |
| Skill 引擎 | `skills/engine.py`、`deliberation.py`、`aggregator.py` | 共识、审议、加权合成 |
| Codex 后端 | `codex_agent_backend.py`、`codex_app_server_transport.py` | 进程隔离、JSON-RPC、工具子进程 |
| 记忆与风险 | `memory.py`、`risk_override.py`、`final_explanation.py` | 历史校准、信号降级、解释拼装 |
| LLM 适配 | `llm_adapter.py`、`provider_trace.py` | 多模型回退、usage/trace、脱敏 |

改这些模块时：优先补/跑相关测试（前端大量 `tested` 标签；后端可对照 `evals/` 与仓库既有 pytest）。

---

## 建议的第一周节奏

1. **D0**：读 README + `.env.example`，本地起 `server`/`webui`，跑一票分析
2. **D1**：跟导览 4–9：API → data_provider → pipeline → storage
3. **D2**：跟导览 8、10：Agent + strategies YAML
4. **D3**：前端 HomePage / 决策信号，或 Bot + 通知二选一深入
5. **之后**：按任务碰热点文件，避免一上来改 orchestrator

---

## 相关文档

- [完整配置与部署指南](full-guide.md)
- [文档中心索引](INDEX.md)
- 仓库根目录 [README.md](../README.md)、[AGENTS.md](../AGENTS.md)
