# AI 圆桌会议系统架构设计与技术规范 (Technical Spec)

## 1. 架构概述

本项目采用基于 LangGraph 的有向无环图（DAG）状态机架构，以实现复杂的多智能体对话路由和状态流转。整体架构分为四个核心层：

1. **表现层 (Presentation Layer)**: 终端 CLI（未来可扩展为 Web API），负责处理用户输入和展示会议流。
2. **编排层 (Orchestration Layer)**: LangGraph 状态机引擎，定义了状态流转图（StateGraph）、节点（Nodes）和边（Edges/Conditional Edges）。
3. **Agent 逻辑层 (Agent Logic Layer)**: 封装了各类角色的具体处理逻辑，包含 `HostAgent`（主持人控场）、`ParticipantAgent`（AI 嘉宾发言）、`HumanAgent`（人类介入）和 `SummarizerAgent`（记录归档）。
4. **模型与工具层 (Model & Tools Layer)**: LangChain 提供的底层 LLM 封装（`ChatOpenAI` 等）以及 Pydantic 的结构化输出校验。

## 2. 状态管理 (State Schema)

LangGraph 依赖全局状态在节点间传递信息。我们定义 `RoundtableState` 如下：

```python
from typing import Annotated, List, Literal, TypedDict
import operator
from pydantic import BaseModel, Field
from langchain_core.messages import BaseMessage

class Participant(BaseModel):
    name: str = Field(description="参会者姓名")
    role_description: str = Field(description="参会者的详细身份、立场和专业背景设定")
    model_name: str = Field(description="该参会者使用的具体模型名称", default="gpt-4o-mini")

class RoundtableState(TypedDict):
    # 会议元数据
    topic: str
    human_mode: Literal["observer", "participant"]
    max_turns: int
    current_turn: int
    
    # 角色信息
    host_name: str
    host_persona: str
    participants: List[Participant]
    
    # 消息历史 (使用 operator.add 追加)
    messages: Annotated[list[BaseMessage], operator.add]
    
    # 路由控制
    next_speaker: str
    
    # 产出结果
    final_document: str
```

## 3. 工作流节点设计 (Node Specifications)

### 3.1 setup_and_recruit (初始化与招募节点)
- **触发条件**: 流程起点 (`START` -> `setup_and_recruit`)。
- **职责**: 
  1. 随机或指定生成一个主持人（Name & Persona）。
  2. 调用 LLM（通常使用强力模型如 `gpt-4o`）并利用 `with_structured_output(RecruitmentResult)` 根据 `topic` 生成 3-4 名参会者的名单。
- **状态更新**: 写入 `host_name`, `host_persona`, `participants`，初始化 `current_turn = 0`。

### 3.2 host_node (主持人控场节点)
- **触发条件**: 会议开始，或某个参会者发言完毕后。
- **职责**:
  1. 读取当前 `messages` 历史。
  2. 结合 `topic`、`participants` 和 `human_mode`，判断当前局势。
  3. 输出一段主持词（串场/提问/总结），并决定 `next_speaker`。
  4. 如果 `current_turn >= max_turns`，强制将 `next_speaker` 设为 `"FINISH"`。
- **状态更新**: 将主持人的发言追加到 `messages`，更新 `next_speaker`，`current_turn += 1`。

### 3.3 participant_node (AI参会者发言节点)
- **触发条件**: `next_speaker` 为某位 AI 参会者。
- **职责**:
  1. 从 `participants` 中提取被点名者的 `role_description`。
  2. 组装 System Prompt（包含其人设），并将历史 `messages` 喂给对应的 LLM。
  3. 生成符合该人设的观点和回复。
- **状态更新**: 将回复追加到 `messages`，清空 `next_speaker`（由条件边交回给 Host）。

### 3.4 human_node (人类发言节点)
- **触发条件**: `next_speaker` 为 `"Human"`。
- **职责**:
  1. 暂停程序执行，通过 `input()` 等待用户在终端输入。
  2. 若用户输入为空，视为放弃发言/跳过。
- **状态更新**: 将人类输入追加到 `messages`（使用 `HumanMessage`）。

### 3.5 generate_document (归档生成节点)
- **触发条件**: `next_speaker` 为 `"FINISH"`。
- **职责**:
  1. 将全部 `messages` 喂给专门的 Summarizer Agent。
  2. 指示其输出标准的 Markdown 会议总结。
  3. 将结果持久化写入本地文件系统（如 `roundtable_report_<timestamp>.md`）。
- **状态更新**: 写入 `final_document`。

## 4. 路由逻辑 (Routing & Edges)

- **条件边 (Conditional Edge) @ `host_node`**:
  创建一个路由函数 `route_from_host(state: RoundtableState) -> str`:
  - `if state["next_speaker"] == "FINISH": return "generate_document"`
  - `elif state["next_speaker"] == "Human": return "human_node"`
  - `elif state["next_speaker"] in [p.name for p in state["participants"]]: return "participant_node"`
  - `else: return "host_node"` (兜底容错，点错名则让主持人重新思考)

- **普通边 (Normal Edges)**:
  - `START` -> `setup_and_recruit`
  - `setup_and_recruit` -> `host_node`
  - `participant_node` -> `host_node`
  - `human_node` -> `host_node`
  - `generate_document` -> `END`

## 5. 项目目录结构

```text
ai-roundtable/
├── config/
│   └── models.toml             # 多模型/多 provider 配置
├── .env.example                # 环境变量模板
├── requirements.txt            # 依赖声明
├── src/                        # 源代码目录
│   ├── __init__.py
│   ├── config.py               # 读取 models.toml 并做配置校验
│   ├── llm_factory.py          # 根据 role/model_key 创建 LLM 实例
│   ├── state.py                # 状态定义 (RoundtableState 等)
│   ├── agents/                 # 节点逻辑实现
│   │   ├── __init__.py
│   │   ├── recruiter.py        # 对应 setup_and_recruit 节点
│   │   ├── host.py             # 对应 host_node 节点
│   │   ├── participant.py      # 对应 participant_node 节点
│   │   └── summarizer.py       # 对应 generate_document 节点
│   ├── graph.py                # LangGraph 组装与编译
├── main.py                     # CLI 入口文件
└── PRD.md                      # 需求文档
```

## 6. 数据流与并发处理

目前 MVP 版本采用**同步单线程阻塞执行**，因为会议本身是线性推进的（一个人说完另一个人说）。在 `src/graph.py` 中使用 `app.stream()` 进行流式处理和状态迭代输出。对于 LLM 调用，建议使用 LangChain 的 `invoke` 或针对未来扩展保留异步 `ainvoke` 的能力。

## 7. 错误处理与容错机制

1. **结构化输出失败**: Host Agent 在输出 `next_speaker` 时必须符合预设枚举。若大模型输出格式错乱，LangChain 的 `with_structured_output` 配合 Pydantic 会抛出解析异常，需在此处实现重试机制（Retry 2 times）。
2. **轮次超限**: 在 `host_node` 必须强制检查 `current_turn >= max_turns`，一旦触发立刻将 `next_speaker` 覆写为 `FINISH`，防止无限循环耗尽 Token。
