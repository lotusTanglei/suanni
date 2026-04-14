#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

cd "$ROOT_DIR"

kill_port() {
  local port="$1"
  if ! command -v lsof >/dev/null 2>&1; then
    return 0
  fi
  local pids
  pids="$(lsof -ti "tcp:${port}" 2>/dev/null || true)"
  if [ -z "${pids}" ]; then
    return 0
  fi
  echo "检测到端口 ${port} 已被占用，正在结束旧进程: ${pids}"
  kill ${pids} >/dev/null 2>&1 || true
  sleep 0.4
  pids="$(lsof -ti "tcp:${port}" 2>/dev/null || true)"
  if [ -n "${pids}" ]; then
    kill -9 ${pids} >/dev/null 2>&1 || true
  fi
}

if ! command -v python3 >/dev/null 2>&1; then
  echo "python3 未安装或不可用"
  exit 1
fi

if ! command -v pnpm >/dev/null 2>&1; then
  echo "pnpm 未安装或不可用"
  echo "请先安装 pnpm: https://pnpm.io/installation"
  exit 1
fi

if [ ! -d "$ROOT_DIR/venv" ]; then
  python3 -m venv "$ROOT_DIR/venv"
fi

"$ROOT_DIR/venv/bin/python" -m pip install -q --upgrade pip
"$ROOT_DIR/venv/bin/pip" install -q -r "$ROOT_DIR/backend/requirements.txt"

if [ ! -d "$ROOT_DIR/frontend/node_modules" ]; then
  (cd "$ROOT_DIR/frontend" && pnpm -s install)
fi

if [ -z "${LLM_KEY_ENCRYPTION_KEY:-}" ]; then
  echo "缺少环境变量 LLM_KEY_ENCRYPTION_KEY，无法创建/更新 LLM（api_key 需要加密落库）。"
  echo "请先执行："
  echo ""
  echo "  export LLM_KEY_ENCRYPTION_KEY=\"$($ROOT_DIR/venv/bin/python -c 'from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())')\""
  echo ""
  echo "然后重新运行：bash start.sh"
  exit 1
fi

kill_port 8000
kill_port 5173

cleanup() {
  if [ -n "${BACKEND_PID:-}" ] && kill -0 "$BACKEND_PID" >/dev/null 2>&1; then
    kill "$BACKEND_PID" >/dev/null 2>&1 || true
  fi
}

trap cleanup EXIT INT TERM

(cd "$ROOT_DIR/backend" && LLM_KEY_ENCRYPTION_KEY="$LLM_KEY_ENCRYPTION_KEY" "$ROOT_DIR/venv/bin/python" -m uvicorn app.api.app:app --host 127.0.0.1 --port 8000 --reload) &
BACKEND_PID=$!

echo "后端已启动: http://127.0.0.1:8000"
echo "前端即将启动..."

cd "$ROOT_DIR/frontend"
pnpm -s dev --host 127.0.0.1 --port 5173
