## 1. 架构设计

```mermaid
graph TD
    A["前端 (Frontend: Next.js + TailwindCSS + Framer Motion)"] -->|HTTP API / SSE| B["后端 (Backend: FastAPI)"]
    B --> C["业务逻辑层 (LangGraph Orchestration)"]
    C --> D["Agent 层 (Host, Participant, Recruiter)"]
    D -->|LLM API| E["大模型服务 (OpenAI / DeepSeek / Claude 等)"]
```

## 2. 技术说明

- **前端技术栈**:
  - 核心框架: `Next.js (App Router) + React 18`
  - 样式方案: `TailwindCSS v3`
  - 动画引擎: `Framer Motion` (用于极致的过渡和微动效)
  - 组件库: 极简定制，不使用臃肿的 UI 库，纯手写配合 `lucide-react` 图标。
  - 数据获取: 原生 `fetch` 结合 `EventSource` (处理后端的流式输出 SSE)。

- **后端技术栈** (基于现有逻辑扩展):
  - 核心框架: `FastAPI` (轻量、高性能、原生支持异步)
  - 编排引擎: `LangGraph`
  - 接口方案: Server-Sent Events (SSE) 以实时将会议事件（招募完毕、AI 发言、请求人类输入、生成总结）推送到前端。

## 3. 路由与 API 定义

### 3.1 前端路由
| 路由 | 用途 |
|------|---------|
| `/` | 首页大厅，包含会议配置和启动入口 |
| `/room` | 核心会议室页面，展示左侧参会者列表和右侧实时对话流 |

### 3.2 后端 API 定义 (FastAPI)
| 接口 | 方法 | 描述 |
|------|------|------|
| `/api/start` | POST | 接收 `topic`, `human_mode`, `max_turns`，初始化 LangGraph 状态并返回 `session_id` |
| `/api/stream/{session_id}` | GET | 建立 SSE 连接，持续接收会议事件流 |
| `/api/input/{session_id}` | POST | 当会议处于等待人类发言状态时，提交人类的文本输入 |

### 3.3 SSE 事件流格式 (EventSource Payload)
前端监听的事件类型 (Event Type)：
- `event: status` -> 状态变更（如："正在招募...", "主持人正在思考..."）
- `event: participants` -> 招募完成，返回参会者列表 JSON
- `event: message` -> 某人发言（包含 `speaker`, `content`, `role`）
- `event: request_human` -> 后端暂停，等待人类输入
- `event: finish` -> 会议结束，返回最终 Markdown 文档内容
- `event: error` -> 会议异常终止

## 4. 核心数据模型

### 4.1 会议状态 (Frontend State)
```typescript
interface Participant {
  name: string;
  role_description: string;
  model_name?: string;
}

interface Message {
  id: string;
  speaker: string;
  role: 'host' | 'participant' | 'human';
  content: string;
  timestamp: string;
}

interface RoomState {
  sessionId: string | null;
  topic: string;
  status: 'idle' | 'recruiting' | 'discussing' | 'waiting_human' | 'summarizing' | 'finished';
  participants: Participant[];
  hostName: string;
  messages: Message[];
  finalDocument: string | null;
}
```

## 5. 动效与性能优化要求

1. **进入会议室动画**: `Framer Motion` 控制的 staggered fade-in，参会者卡片逐个从左侧滑入 (`delay: i * 0.1`)。
2. **打字机效果**: 收到 `message` 事件时，如果是大段文本，可结合流式分块渲染；如果是一次性返回，可做渐进式显现，而非生硬弹出。
3. **呼吸灯状态**: 当前正在发言的参会者卡片，应用 CSS `animate-pulse` 或自定义的关键帧发光效果。
4. **性能监控**: 对话消息超过 50 条后，前端使用简单的虚拟列表或保证平滑滚动的 `scrollIntoView` 策略。