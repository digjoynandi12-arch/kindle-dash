#!/bin/sh
# Hides the Kindle UI, runs the dashboard loop, and exits back to the normal
# Kindle when the power button is pressed or the screen is tapped.
EXT="$(cd "$(dirname "$0")/.." && pwd)"
LOG="$EXT/dash.log"
FLAG="$EXT/exit.flag"
log() { echo "$(date '+%F %T') $*" >> "$LOG"; }

# only kill the old loop if that process really is dash.sh (pids are reused after a reboot)
pid=$(cat "$EXT/dash.pid" 2>/dev/null)
[ -n "$pid" ] && grep -q "dash.sh" "/proc/$pid/cmdline" 2>/dev/null && kill "$pid" 2>/dev/null
rm -f "$FLAG" "$EXT/watch.pids"

sleep 2   # let the Library / KUAL close first
lipc-set-prop com.lab126.powerd preventScreenSaver 1
# stop the Kindle UI so it never draws over the dashboard
stop lab126_gui >/dev/null 2>&1 || /etc/init.d/framework stop >/dev/null 2>&1
initctl stop webreader >/dev/null 2>&1
sleep 2
eips -c >/dev/null 2>&1

sh "$EXT/bin/dash.sh" &
echo $! > "$EXT/dash.pid"

# ---- exit watchers
# Input devices: any power-button press or screen tap ends the dashboard.
# Sensors that send events on their own (accelerometer, cover magnet) are skipped.
sleep 3   # ignore the tap that launched us
awk '
    /^N: Name=/ { name = $0; sub(/^N: Name="/, "", name); sub(/"$/, "", name) }
    /^H: Handlers=/ { h = $0; sub(/^H: Handlers=/, "", h); n = split(h, f, " ")
                      for (i = 1; i <= n; i++) if (f[i] ~ /^event[0-9]+$/) print f[i] "|" name }
' /proc/bus/input/devices 2>/dev/null > "$EXT/inputs.txt"

while IFS='|' read -r ev name; do
    case "$(echo "$name" | tr 'A-Z' 'a-z')" in
        *accel*|*gyro*|*sensor*|*hall*|*light*|*proximity*)
            log "input skip: $ev ($name)"; continue ;;
    esac
    log "input watch: $ev ($name)"
    ( dd if="/dev/input/$ev" of=/dev/null bs=16 count=1 2>/dev/null \
        && echo "$ev ($name)" > "$FLAG" ) &
    echo $! >> "$EXT/watch.pids"
done < "$EXT/inputs.txt"

# Backup: the Kindle's own power events, if it sends them.
( lipc-wait-event com.lab126.powerd goingToScreenSaver,readyToSuspend,suspending >/dev/null 2>&1 \
    && echo "powerd event" > "$FLAG" ) &
echo $! >> "$EXT/watch.pids"
( lipc-wait-event com.lab126.hal powerButtonPressed >/dev/null 2>&1 \
    && echo "hal powerButtonPressed" > "$FLAG" ) &
echo $! >> "$EXT/watch.pids"

while [ ! -s "$FLAG" ]; do sleep 1; done
log "exit by: $(cat "$FLAG")"
sh "$EXT/bin/stop.sh"
