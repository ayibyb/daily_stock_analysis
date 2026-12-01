# 项目规则与协作入口

股票智能分析系统（daily_stock_analysis）：抓取多市场行情/新闻 → LLM 分析 → 生成决策报告 → 推送；同时提供 Web/桌面工作台、Agent 策略问股、告警、选股、持仓与回测。

## 1. 权威边界（不要制造第二份真源）

| 内容 | 唯一真源 | 说明 |
| --- | --- | --- |
| 仓库开发规则、验证矩阵、交付结构、PR 规范 | `AGENTS.md` | 本文件不复述规则；冲突时以 `AGENTS.md` 为准 |
| 专题行为、字段契约、排障、部署细节 | `docs/*.md`（入口 `docs/INDEX.md`） | `.dev/product/`、`.dev/technical/` 只收敛规格与契约结论，并引用对应专题文档 |
| 用户可见行为与验收 | `.dev/product/` | 改动用户可感知行为时先改这里 |
| 执行责任、架构与契约 | `.dev/technical/` | 跨模块契约只在这里定义一次 |
| 待办与设计切片 | `.dev/backlog.md` | 只能通过 `backlog` 工具写入 |
| 任务计划、报告、证据 | `.dev/work/<taskId>/` | 过程记录，不是规则 |

`CLAUDE.md` 是 `AGENTS.md` 的软链接；`.github/copilot-instructions.md`、`.github/instructions/**`、`.claude/skills/**` 是镜像或补充。改动 AI 协作资产后执行 `python scripts/check_ai_assets.py`。

## 2. 技术栈与目录职责

- 后端：Python 3.10+，FastAPI + SQLAlchemy(SQLite)，pytest
- 前端：React 19 + TypeScript + Vite + Tailwind + Zustand（`apps/dsa-web/`），测试 Vitest / Playwright
- 桌面端：Electron（`apps/dsa-desktop/`）
- `main.py`：统一 CLI 入口（分析、定时、回测、持仓、Web/服务启动）
- `server.py` / `api/`：FastAPI 服务与 `/api/v1` 路由聚合
- `src/core/`：主流程编排、大盘复盘、回测引擎、交易日历、市场画像
- `src/services/`：业务服务层（任务、分析、告警、决策信号、组合、选股、历史、诊断）
- `src/repositories/` + `src/storage.py`：数据访问与 ORM/迁移（SQLite）
- `src/agent/`：策略问股 Agent（编排、工具、skills、strategies、会话记忆）
- `src/llm/`：LLM 后端抽象与 provider 适配
- `src/schemas/`：报告与领域数据结构（Pydantic）
- `src/formatters.py`、`src/share_image.py`、`src/md2img.py`、`src/report_language.py`：报告渲染、分享图与语言
- `data_provider/`：多数据源适配与 fallback
- `bot/`：IM Bot 接入与命令
- `apps/dsa-web/`、`apps/dsa-desktop/`：Web 与桌面客户端
- `scripts/`、`.github/workflows/`、`docker/`：脚本、CI、部署
- `tests/`、`evals/`：pytest 测试与评估入口

## 3. 常用命令

```bash
python main.py                 # 默认每日分析
python main.py --dry-run       # 只取数不调 LLM
python main.py --stocks 600519,hk00700,AAPL
python main.py --market-review # 仅大盘复盘
python main.py --serve-only    # 仅启动 FastAPI
python main.py --webui-only    # 仅启动 Web 工作台
./scripts/ci_gate.sh           # 后端门禁
cd apps/dsa-web && npm run lint && npm run build && npm run test
```

完整验证矩阵见 `AGENTS.md` 第 6 节；运行与部署见 `.dev/technical/03-运行部署与验证.md`。
