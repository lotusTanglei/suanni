# 系统架构 (Architecture)

## 1. 技术选型

- **语言**: JavaScript / Python
- **框架**: 前端 React，后端 LangGraph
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
- `backend/main.py`: 后端服务入口 (main)
- `frontend/src/types/index.ts`: 前端类型入口 (main)

**主要数据流与交互**:
后端的执行路径：从 `setup_and_recruit` 节点流转，经 `host_facilitate` 控场，然后条件路由至 `participant_speak` 或 `human_speak`，最后抵达 `generate_document`。
前端的执行路径：主要通过 `App.tsx` 挂载，利用 `LiveRoom`, `Lobby`, `ReportView` 组件完成渲染。

## 5. ADR 快速索引

| 决策 ID | 决策主题 | 状态 | 日期 | 链接 |
|:--|:--|:--|:--|:--|
| - | 暂无记录 | - | - | [4_DECISIONS.md](4_DECISIONS.md) |