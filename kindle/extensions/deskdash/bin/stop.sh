#!/bin/sh
# Stops the dashboard and brings the normal Kindle UI back.
EXT="$(cd "$(dirname "$0")/.." && pwd)"
# only kill the old loop if that process really is dash.sh (pids are reused after a reboot)
pid=$(cat "$EXT/dash.pid" 2>/dev/null)
[ -n "$pid" ] && grep -q "dash.sh" "/proc/$pid/cmdline" 2>/dev/null && kill "$pid" 2>/dev/null
if [ -f "$EXT/watch.pids" ]; then
    for p in $(cat "$EXT/watch.pids"); do kill "$p" 2>/dev/null; done
fi
killall dd lipc-wait-event 2>/dev/null
rm -f "$EXT/dash.pid" "$EXT/watch.pids" "$EXT/exit.flag"
lipc-set-prop com.lab126.powerd preventScreenSaver 0
eips -c >/dev/null 2>&1
start lab126_gui >/dev/null 2>&1 || /etc/init.d/framework start >/dev/null 2>&1
echo "$(date '+%F %T') stopped" >> "$EXT/dash.log"
