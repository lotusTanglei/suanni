# AI 圆桌会议系统 (Multi-Agent Roundtable)

这是一个基于大语言模型多智能体 (Multi-Agent) 的圆桌会议模拟系统。系统支持自动招募不同立场的 AI 角色参与讨论，并通过图执行流 (LangGraph) 控制会议进程，最后生成会议总结报告。

## 项目结构

本仓库采用标准的前后端分离架构 (Monorepo 风格)：

```text
round-table/
├── backend/          # Python 后端代码 (LangGraph + OpenAI/Zhipu API)
│   ├── app/          # 后端核心业务逻辑
│   │   ├── agents/   # 各种角色的 AI Agent 定义
│   │   ├── core/     # 核心配置、状态定义与 LLM 工厂
│   │   └── graph.py  # LangGraph 工作流定义
│   ├── config/       # 配置文件 (models.toml 等)
│   ├── reports/      # 自动生成的会议总结报告存放目录
│   ├── main.py       # 后端 CLI 入口
│   ├── requirements.txt
│   └── .env          # 后端环境变量 (需自行配置)
│
├── frontend/         # 前端代码 (React + Vite + TailwindCSS)
│   ├── src/          # 前端核心源码 (组件、页面、状态管理)
│   ├── package.json  
│   └── vite.config.ts
│
├── .docs/            # 项目自动维护的架构文档和能力矩阵
├── venv/             # Python 虚拟环境 (建议建在根目录)
└── README.md         # 本文件
```

## 快速开始

### 1. 后端启动 (CLI 模式)

1. 确保已在根目录创建虚拟环境并激活：
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   ```
2. 进入 `backend` 目录，安装依赖：
   ```bash
   cd backend
   pip install -r requirements.txt
   ```
3. 配置环境变量：复制 `backend/.env.example` 为 `backend/.env` 并填入相应的 API Key。
4. 运行系统：
   ```bash
   python main.py "人工智能对就业市场的影响" --mode observer --turns 5
   ```

### 2. 前端启动 (Web 模式)

*(注意：需搭配后端 API 接口运行，请确保后端服务已实现并启动)*

1. 进入 `frontend` 目录：
   ```bash
   cd frontend
   ```
2. 安装依赖并启动：
   ```bash
   pnpm install
   pnpm dev
   ```

## 文档体系

本项目使用 `project-knowledge` 进行文档管理，核心设计与能力矩阵见根目录的 `.docs/` 文件夹。
可以使用 `project-knowledge sync` 自动同步代码与架构文档。
