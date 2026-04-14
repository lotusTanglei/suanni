# 多 LLM 注册表 + 会议角色实例（落库 & 上下文共享）Spec

## Why
当前项目需要回归“多 LLM 圆桌”的初衷：可管理多个 LLM，自动选主持人并为每个 LLM 分配角色与提示词，在共享上下文下完成讨论与产出报告。

## What Changes
- 新增 LLM 配置注册表（`llm_profiles`）与会议内角色实例表（`meeting_agents`），LLM 信息落库，支持管理页面 CRUD。
- 会话启动改为“选择多个 LLM Profile 作为候选池”，后端自动选主持人并分配角色/提示词/温度，随后执行会议。
- 上下文共享改为以 DB 记录为唯一来源：每个角色生成回复时都能看到其他角色说过什么。
- **BREAKING**：废弃“单模型/临时 BYOK 输入直接开会”的旧启动方式与相关前端逻辑；迁移到“LLM 管理 + 选池开会”。

## Impact
- Affected specs:
  - LLM 管理（增删改查、密钥落库与安全）
  - 会议创建（选择 LLM 池、主持人自动选择）
  - 角色分配（host 输出结构化配置）
  - 会议执行（多模型实例化、共享上下文）
  - 实时推流（SSE events 扩展）
  - 前端页面（LLM 管理页、Lobby 改造、圆桌动画数据源）
- Affected code:
  - backend/app/api/app.py（API 结构调整）
  - backend/app/service/runner.py（按 meeting_agents 实例化与执行）
  - backend/app/core/db.py（新增表结构）
  - backend/app/core/runtime.py（会话机密管理与事件写入）
  - frontend/src/components/Lobby.tsx（从“手填 BYOK”改为“选择 LLM 池”）
  - frontend/src/pages（新增 LLM 管理页面）
  - frontend/src/store/useStore.ts（LLM 列表与选择状态）

## ADDED Requirements

### Requirement: LLM Profiles（LLM 配置落库）
系统 SHALL 提供 LLM Profile 的持久化存储与管理能力。
- 字段最小集合：`name`, `provider`, `model`, `base_url`, `api_key_encrypted`, `created_at`, `updated_at`。
- `api_key` 必须落库，但 SHALL 以密文形式存储。
- 系统 SHALL 提供 `has_key`（布尔）用于 UI 展示，且 API 响应 SHALL 不返回明文 `api_key`。

#### Scenario: 新建 LLM Profile
- **WHEN** 用户在 LLM 管理页填写并保存
- **THEN** 后端落库一条 `llm_profiles` 记录，`api_key_encrypted` 为密文，响应不包含明文 key

### Requirement: 主密钥加密
系统 SHALL 使用服务端主密钥对 LLM `api_key` 进行加密存储。
- 环境变量：`LLM_KEY_ENCRYPTION_KEY`
- 若未配置该环境变量，系统 SHALL 拒绝创建/更新包含 `api_key` 的 LLM Profile，并返回明确错误。

#### Scenario: 缺少主密钥
- **WHEN** 用户尝试创建/更新带 api_key 的 LLM Profile
- **THEN** 返回 500/400（以实现为准）并提示缺少 `LLM_KEY_ENCRYPTION_KEY`

### Requirement: Meeting Agents（会议角色实例）
系统 SHALL 为每次会议创建 `meeting_agents`，用于绑定某个 LLM Profile 并记录角色信息。
- 字段最小集合：`meeting_id`, `llm_profile_id`, `name`, `kind(host/participant/human)`, `is_host`, `role_label`, `prompt`, `temperature`。

#### Scenario: 创建会议并分配角色
- **WHEN** 用户创建会议并选择若干 `llm_profile_ids`
- **THEN** 系统自动选出 1 个 host，并为所有入选 LLM 写入 meeting_agents（含 prompt/temperature）

### Requirement: Host 角色分配（结构化输出）
系统 SHALL 使用主持人 LLM 为每个参与者生成结构化角色分配结果并写库。
- 主持人输出必须可解析为 JSON，并包含每个 agent 的 `role_label/prompt/temperature`。
- 系统 SHALL 校验输出完整性（每个入选 LLM 都有分配结果），否则回退到内置默认分配模板。

#### Scenario: Host 输出不完整
- **WHEN** 主持人输出缺少部分参与者配置
- **THEN** 系统对缺失部分使用默认配置补齐，并继续会议

### Requirement: 上下文共享（DB as source of truth）
系统 SHALL 保证所有角色在生成回复时能够看到同一份会议上下文。
- 上下文 SHALL 由 DB 中该会议的 `messages` 生成（按 seq/time 排序）。
- 每条消息写库后 SHALL 立即产生对应 `events` 并通过 SSE 推送。

#### Scenario: 多角色共享上下文
- **WHEN** 任一角色生成发言
- **THEN** prompt 输入中包含其他角色的历史发言（至少最近 N 条）

### Requirement: LLM 管理页面
前端 SHALL 提供独立的 LLM 管理页面，支持 CRUD。
- 页面 SHALL 支持移动端交互。
- `api_key` 输入框 SHALL 使用密码输入（masked）。

## MODIFIED Requirements

### Requirement: 会议创建（替代 /api/start）
系统 SHALL 提供会议创建 API，以选择 LLM 池开会为入口。
- 新入口：`POST /api/meetings`（或在现有 API 下实现等价路径）
- 输入包含：`topic/max_turns/human_mode/llm_profile_ids[]`
- 输出包含：`meeting_id`

### Requirement: SSE 事件语义
系统 SHALL 扩展 SSE 事件类型以支撑前端圆桌动画与详情展示。
- 至少包括：`status`, `host_selected`, `agents_assigned`, `message`, `speaker_change`, `report`, `error`

## REMOVED Requirements

### Requirement: 手填 BYOK 直接开会（旧 Lobby 逻辑）
**Reason**: 与“多 LLM + 自动主持人 + 角色分配”的核心目标冲突，且无法形成可管理的 LLM 资产。
**Migration**: 提供 LLM 管理页先录入 LLM Profiles，再在 Lobby 选择 LLM 池创建会议。

