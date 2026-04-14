# Tasks

- [x] Task 1: 数据库扩展（LLM Profiles + Meeting Agents + 消息关联）
  - [x] 新增表：`llm_profiles`、`meeting_agents`，为 `messages` 增加 `meeting_agent_id`（或等价关联）
  - [x] 扩展 `events`：新增 `host_selected`、`agents_assigned` 等事件 payload 结构
  - [x] 处理现有 SQLite 文件：迁移到 v3 或使用新文件名避免旧 schema 冲突

- [x] Task 2: 密钥加密与解密能力
  - [x] 引入加密实现（基于 `LLM_KEY_ENCRYPTION_KEY`）
  - [x] 创建/更新 LLM profile 时加密；读取用于实例化时解密
  - [x] API 响应绝不返回明文 key，仅返回 `has_key`

- [x] Task 3: LLM 管理 API（CRUD）
  - [x] `GET /api/llms` 列表（含 has_key）
  - [x] `POST /api/llms` 创建
  - [x] `PATCH /api/llms/{id}` 更新
  - [x] `DELETE /api/llms/{id}` 删除

- [x] Task 4: 会议创建与主持人/角色分配（服务端）
  - [x] 新建会议 API：`POST /api/meetings`（入参包含 llm_profile_ids）
  - [x] 自动选择 host（默认随机，写入 meeting_agents）
  - [x] host 生成结构化角色分配 JSON；落库 meeting_agents；SSE 推送 `host_selected/agents_assigned`

- [x] Task 5: 会议执行引擎改造（多 LLM + 上下文共享）
  - [x] runner 按 meeting_agents 解密并实例化各自 LLM（不同 model/base_url/key/temperature）
  - [x] 上下文构造从 DB messages 生成（window + 可选 summary）
  - [x] 全流程写库并推送 SSE：message/speaker_change/status/report/error

- [x] Task 6: 前端 LLM 管理页面
  - [x] 新增页面：LLM 列表 + 新增/编辑/删除表单（api_key 密码框）
  - [x] 接入 `/api/llms` CRUD

- [x] Task 7: 前端 Lobby 改造为“选择 LLM 池创建会议”
  - [x] Lobby 显示可选 LLM Profiles（多选）
  - [x] 调用 `POST /api/meetings` 创建会议并进入 LiveRoom
  - [x] 移除手填 BYOK 输入相关代码路径

- [x] Task 8: 前后端联调与验证
  - [x] 后端启动后：创建 llm_profiles → 选择池创建会议 → SSE 看到 host_selected/agents_assigned/message/report
  - [x] 前端 build 通过（pnpm build）

# Task Dependencies
- Task 4 depends on Task 1, Task 2
- Task 5 depends on Task 1, Task 2, Task 4
- Task 6 can run in parallel with Task 1-5
- Task 7 depends on Task 3, Task 4
- Task 8 depends on Task 1-7
