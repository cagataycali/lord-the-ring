#!/bin/sh
# Install/uninstall the ring bridge as a LaunchAgent on this Mac (technology.tiny.ring-bridge). Usage: install|uninstall|status
set -e
LABEL=technology.tiny.ring-bridge
PLIST=$HOME/Library/LaunchAgents/$LABEL.plist
REPO=$(cd "$(dirname "$0")/.." && pwd)
case "${1:-status}" in
install)
  mkdir -p "$HOME/Library/LaunchAgents" "$HOME/.tiny/ring"
  cat > "$PLIST" <<PL
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>Label</key><string>$LABEL</string>
  <key>ProgramArguments</key><array>
    <string>$REPO/.venv/bin/ring-cli</string><string>bridge</string>
    <string>--evidence</string><string>$HOME/.tiny/ring/bridge.jsonl</string>
    <string>--days</string><string>3</string>
  </array>
  <key>WorkingDirectory</key><string>$REPO</string>
  <key>RunAtLoad</key><true/><key>KeepAlive</key><true/>
  <key>StandardOutPath</key><string>$HOME/.tiny/ring/bridge.out.log</string>
  <key>StandardErrorPath</key><string>$HOME/.tiny/ring/bridge.err.log</string>
</dict></plist>
PL
  launchctl bootout gui/$(id -u) "$PLIST" 2>/dev/null || true
  launchctl bootstrap gui/$(id -u) "$PLIST" && echo "installed $LABEL";;
uninstall) launchctl bootout gui/$(id -u) "$PLIST" 2>/dev/null; rm -f "$PLIST"; echo "removed";;
status) launchctl print gui/$(id -u)/$LABEL 2>/dev/null | grep -E 'state|pid' || echo "not loaded"; tail -5 "$HOME/.tiny/ring/bridge.err.log" 2>/dev/null;;
esac
