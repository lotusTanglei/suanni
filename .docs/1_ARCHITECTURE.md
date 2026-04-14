# 系统架构 (Architecture)

## 1. 技术选型

- **语言**: JavaScript / Python
- **框架**: 前端 React/Vite，后端 FastAPI + SSE + LangGraph
- **包管理器**: 前端 pnpm，后端 pip
- **Monorepo**: 是 (分为 frontend, backend)

## 2. 分层架构

基于模块层级划分：
- `backend`: Python 后端层
- `frontend`: React 前端层
- `venv`: 虚拟环境配置层
- `.docs`, `.trae`: 配置及知识库管理

## 3. 模块职责映射

| 层级 | 核心文件/目录 | 职责说明 |
|:--|:--|:--|
| unknown | `.docs` | 知识库文档 |
| unknown | `.trae` | Trae IDE 配置 |
| unknown | `backend` | Python 后端服务，包含 agents, core, graph.py 等核心逻辑 |
| unknown | `frontend` | 前端 React 应用，包含组件与页面 |
| config | `venv` | 依赖配置与运行环境 |

## 4. 核心执行流程

**系统入口**:
- `backend/app/api/app.py`: 后端 API 入口（FastAPI）
- `frontend/src/App.tsx`: 前端 UI 入口（React）

**主要数据流与交互**:
后端的执行路径：通过 `POST /api/meetings` 创建会议，自动选主持人并写入 meeting_agents，随后 runner 后台启动工作流。全程将消息与状态写入 DB，并通过 `GET /api/meetings/{id}/events` 以 SSE 推送给前端。
前端的执行路径：主要通过 `App.tsx` 挂载，利用 `LLMManager` 管理 LLM Profiles，`Lobby` 选择 LLM 池创建会议，`LiveRoom` 订阅 SSE 驱动圆桌动画与消息流，最终在 `ReportView` 展示总结报告。

## 5. ADR 快速索引

| 决策 ID | 决策主题 | 状态 | 日期 | 链接 |
|:--|:--|:--|:--|:--|
| - | 暂无记录 | - | - | [4_DECISIONS.md](4_DECISIONS.md) |
