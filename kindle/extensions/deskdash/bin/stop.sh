#!/bin/sh
# Stops the dashboard and brings the normal Kindle UI back.
EXT="$(cd "$(dirname "$0")/.." && pwd)"
[ -f "$EXT/dash.pid" ] && kill "$(cat "$EXT/dash.pid")" 2>/dev/null
rm -f "$EXT/dash.pid"
lipc-set-prop com.lab126.powerd preventScreenSaver 0
start lab126_gui >/dev/null 2>&1 || /etc/init.d/framework start >/dev/null 2>&1
