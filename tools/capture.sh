#!/usr/bin/env bash
# Live HCI snoop capture from the Pixel (btsnoop socket, Developer options → "Enable Bluetooth HCI snoop log socket").
# usage: tools/capture.sh start [tag]   → background reader, writes captures/btsnoop_<tag>_<ts>.log, pid in captures/.cap.pid
#        tools/capture.sh mark "text"   → appends {ts,text} to captures/markers.jsonl (correlate app actions ↔ ATT)
#        tools/capture.sh stop          → kills reader, decodes to .att.jsonl + .txt via tools/btsnoop_att.py
set -euo pipefail
# SERIAL=<adb serial> picks one phone when several are attached (`adb devices`); unset = adb's default device.
ADB="${ADB:-$(command -v adb || echo "$HOME/Library/Android/sdk/platform-tools/adb")}${SERIAL:+ -s $SERIAL}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"; CAP="$ROOT/captures"; mkdir -p "$CAP"
case "${1:-}" in
  start)
    tag="${2:-live}"; ts="$(date -u +%Y%m%dT%H%M%SZ)"; out="$CAP/btsnoop_${tag}_${ts}.log"
    $ADB forward tcp:8872 tcp:8872 >/dev/null
    nohup python3 -c "import socket,sys;s=socket.create_connection(('127.0.0.1',8872));f=open(sys.argv[1],'wb')
for b in iter(lambda:s.recv(65536),b''): f.write(b); f.flush()" "$out" >/dev/null 2>"$CAP/.cap.err" &
    echo $! >"$CAP/.cap.pid"; echo "$out" >"$CAP/.cap.file"
    sleep 1; kill -0 "$(cat "$CAP/.cap.pid")" 2>/dev/null || { echo "reader died: $(cat "$CAP/.cap.err")"; exit 1; }
    echo "capturing → $out (pid $(cat "$CAP/.cap.pid"))";;
  mark)
    printf '{"ts":"%s","text":%s}\n' "$(date -u +%FT%T.%3NZ 2>/dev/null || date -u +%FT%TZ)" "$(python3 -c 'import json,sys;print(json.dumps(sys.argv[1]))' "${2:-}")" >>"$CAP/markers.jsonl"
    echo "marked: ${2:-}";;
  stop)
    kill "$(cat "$CAP/.cap.pid")" 2>/dev/null || true; f="$(cat "$CAP/.cap.file")"; cd "$ROOT"; f="${f#"$ROOT"/}"  # repo-relative: no home path in the .txt
    python3 "$ROOT/tools/btsnoop_att.py" "$f" --json "${f%.log}.att.jsonl" >"${f%.log}.txt" 2>/dev/null || true
    echo "stopped; $(wc -c <"$f") bytes → ${f%.log}.txt / .att.jsonl"; tail -5 "${f%.log}.txt";;
  *) sed -n 2,5p "$0"; exit 2;;
esac
