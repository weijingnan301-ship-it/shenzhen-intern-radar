#!/usr/bin/env bash
# 注册 macOS launchd 定时任务：每天 HOUR:MINUTE 跑一次 `radar push`
# 用法：./scripts/install_launchd.sh [HOUR] [MINUTE]   （默认 9:00）
set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
LABEL="com.shenzhen-intern-radar.daily"
PLIST="$HOME/Library/LaunchAgents/$LABEL.plist"
HOUR="${1:-9}"
MINUTE="${2:-0}"

if [ ! -f "$PROJECT_DIR/.env" ]; then
  echo "提示：还没有 $PROJECT_DIR/.env，定时任务会失败。先把 .env.example 复制为 .env 并填好 key / webhook。"
fi

mkdir -p "$HOME/Library/LaunchAgents"

cat > "$PLIST" <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>$LABEL</string>
    <key>ProgramArguments</key>
    <array>
        <string>/bin/bash</string>
        <string>$PROJECT_DIR/scripts/daily.sh</string>
    </array>
    <key>WorkingDirectory</key>
    <string>$PROJECT_DIR</string>
    <key>StartCalendarInterval</key>
    <dict>
        <key>Hour</key>
        <integer>$HOUR</integer>
        <key>Minute</key>
        <integer>$MINUTE</integer>
    </dict>
    <key>StandardOutPath</key>
    <string>$PROJECT_DIR/data/launchd.out.log</string>
    <key>StandardErrorPath</key>
    <string>$PROJECT_DIR/data/launchd.err.log</string>
</dict>
</plist>
EOF

launchctl bootout "gui/$(id -u)/$LABEL" 2>/dev/null || true
launchctl bootstrap "gui/$(id -u)" "$PLIST"
echo "已安装 launchd：$PLIST"
echo "每天 $HOUR:$(printf '%02d' "$MINUTE") 运行 $PROJECT_DIR/scripts/daily.sh"
