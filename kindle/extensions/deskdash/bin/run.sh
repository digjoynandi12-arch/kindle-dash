#!/bin/sh
# Hides the Kindle UI, runs the dashboard loop, and waits for the power button to exit.
EXT="$(cd "$(dirname "$0")/.." && pwd)"

[ -f "$EXT/dash.pid" ] && kill "$(cat "$EXT/dash.pid")" 2>/dev/null

sleep 2   # let KUAL close first
lipc-set-prop com.lab126.powerd preventScreenSaver 1
# stop the Kindle UI so it never draws over the dashboard
stop lab126_gui >/dev/null 2>&1 || /etc/init.d/framework stop >/dev/null 2>&1
initctl stop webreader >/dev/null 2>&1
sleep 2
eips -c >/dev/null 2>&1

sh "$EXT/bin/dash.sh" &
echo $! > "$EXT/dash.pid"

# a short press of the power button exits back to the normal Kindle
lipc-wait-event com.lab126.powerd goingToScreenSaver >/dev/null 2>&1 && sh "$EXT/bin/stop.sh"
