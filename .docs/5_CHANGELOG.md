# 文档变更日志 (Changelog)

> 格式说明：按日期分组，每条记录包含变更类型、目标文档、变更摘要。由 AI 在 `sync` 操作时自动追加。

## 2026-04-13

- `INIT` 0_INDEX.md: 初始化项目文档索引
- `INIT` 1_ARCHITECTURE.md: 初始化系统架构文档
- `INIT` 2_CAPABILITIES.md: 初始化能力矩阵
- `INIT` 3_ROADMAP.md: 初始化路线图模板
- `INIT` 4_DECISIONS.md: 初始化 ADR 模板
- `INIT` 5_CHANGELOG.md: 初始化变更日志模板

## 2026-04-15

- `SYNC` 1_ARCHITECTURE.md: 更新后端入口与数据流（FastAPI + SSE + meeting/llm 管理与执行流）
- `SYNC` 2_CAPABILITIES.md: 同步新增能力项（LLM Profiles/Meetings API/加密/事件推流/管理页）
