#!/usr/bin/env bash
# 每日运行入口：抓取 → 过滤 → LLM 分析 → 飞书推送
set -euo pipefail

cd "$(dirname "$0")/.."
mkdir -p data

# launchd 的 PATH 只有 /usr/bin:/bin，系统自带 python3 没有装依赖。
# install_launchd.sh 会把解释器路径写进 RADAR_PYTHON 环境变量。
if [ -n "${RADAR_PYTHON:-}" ]; then
  PY="$RADAR_PYTHON"
elif [ -x ".venv/bin/python" ]; then
  PY=".venv/bin/python"
else
  PY="$(command -v python3)"
fi

"$PY" -m radar push >> data/daily.log 2>&1
