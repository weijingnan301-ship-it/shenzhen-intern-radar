#!/usr/bin/env bash
# 卸载 launchd 定时任务
set -euo pipefail

LABEL="com.shenzhen-intern-radar.daily"
PLIST="$HOME/Library/LaunchAgents/$LABEL.plist"

launchctl bootout "gui/$(id -u)/$LABEL" 2>/dev/null || true
rm -f "$PLIST"
echo "已卸载 launchd 定时任务：$LABEL"
