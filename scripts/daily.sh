#!/usr/bin/env bash
# 每日运行入口：抓取 → 过滤 → LLM 分析 → 飞书推送
set -euo pipefail

cd "$(dirname "$0")/.."
mkdir -p data

if [ -x ".venv/bin/python" ]; then
  PY=".venv/bin/python"
else
  PY="python3"
fi

"$PY" -m radar push >> data/daily.log 2>&1
