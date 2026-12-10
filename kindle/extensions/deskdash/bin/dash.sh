#!/bin/sh
# Desk Dashboard main loop. Started by start.sh; runs until stop.sh or a reboot.
#   - every minute: redraws only the clock digits that changed (fast partial refresh)
#   - every FETCH_EVERY minutes: downloads dash.png; full refresh if it changed
#   - every hour: full refresh to clear e-ink ghosting

EXT="$(cd "$(dirname "$0")/.." && pwd)"
. "$EXT/config.sh"
C="$EXT/cache"
LOG="$EXT/dash.log"
mkdir -p "$C"

log() { echo "$(date '+%F %T') $*" >> "$LOG"; }
num() { echo "$1" | sed 's/^0*//;s/^$/0/'; }   # "08" -> 8 (avoid octal maths)

# keep the log small
[ -f "$LOG" ] && [ "$(wc -c < "$LOG")" -gt 200000 ] && mv "$LOG" "$LOG.old"

wifi_up() {
    [ "$(lipc-get-prop com.lab126.wifid cmState 2>/dev/null)" = "CONNECTED" ] && return 0
    lipc-set-prop com.lab126.cmd wirelessEnable 1 2>/dev/null
    i=0
    while [ $i -lt 40 ]; do
        sleep 1
        [ "$(lipc-get-prop com.lab126.wifid cmState 2>/dev/null)" = "CONNECTED" ] && return 0
        i=$((i + 1))
    done
    log "wifi not connected"
    return 1
}

# get <file>: download into the cache; keeps the old copy if it fails
get() {
    url="$BASE_URL/$1?t=$(date +%s)"
    if curl -fsSL --connect-timeout 15 --max-time 60 -o "$C/$1.tmp" "$url" 2>>"$LOG" \
        || curl -kfsSL --connect-timeout 15 --max-time 60 -o "$C/$1.tmp" "$url" 2>>"$LOG"; then
        mv "$C/$1.tmp" "$C/$1"
        return 0
    fi
    rm -f "$C/$1.tmp"
    log "download failed: $1"
    return 1
}

get_tiles() {
    get layout.env || return 1
    for f in 0 1 2 3 4 5 6 7 8 9; do get "d$f.png"; done
    get colon.png
    for l in 0 10 20 30 40 50 60 70 80 90 100; do
        get "batt_$l.png"
        get "batt_${l}_c.png"
    done
    date +%j > "$C/tiles.day"
}

draw_battery() {
    lvl=$(lipc-get-prop com.lab126.powerd battLevel 2>/dev/null)
    [ -z "$lvl" ] && lvl=$(gasgauge-info -c 2>/dev/null | tr -dc 0-9)
    [ -z "$lvl" ] && return
    r=$(( (lvl + 5) / 10 * 10 ))
    [ $r -gt 100 ] && r=100
    f="$C/batt_$r.png"
    [ "$(lipc-get-prop com.lab126.powerd isCharging 2>/dev/null)" = "1" ] && f="$C/batt_${r}_c.png"
    [ -f "$f" ] && eips -g "$f" -x "$BATT_X" -y "$BATT_Y" >/dev/null 2>&1
}

PREV="----"
draw_clock() {
    hm=$(TZ="$TZ_POSIX" date +%H%M)
    set -- $DIGIT_X
    i=1
    for x in "$@"; do
        ch=$(echo "$hm" | cut -c$i)
        old=$(echo "$PREV" | cut -c$i)
        if [ "$ch" != "$old" ] && [ -f "$C/d$ch.png" ]; then
            eips -g "$C/d$ch.png" -x "$x" -y "$CLOCK_Y" >/dev/null 2>&1
        fi
        i=$((i + 1))
    done
    PREV="$hm"
}

full_redraw() {
    if [ -f "$C/shown.png" ]; then
        eips -f -g "$C/shown.png" >/dev/null 2>&1
    else
        eips -c >/dev/null 2>&1
        [ -f "$C/colon.png" ] && eips -g "$C/colon.png" -x "$COLON_X" -y "$CLOCK_Y" >/dev/null 2>&1
    fi
    PREV="----"
    draw_battery
}

# ---- start
log "start"
wifi_up && get_tiles
[ -f "$C/layout.env" ] || { log "no layout.env yet; check BASE_URL in config.sh"; eips 2 2 "Desk Dashboard: cannot reach $BASE_URL"; exit 1; }
. "$C/layout.env"

LAST_FETCH=-9999
LAST_HOUR=""
while :; do
    now=$(date +%s)
    min_now=$((now / 60))
    hour=$(TZ="$TZ_POSIX" date +%H)
    minute=$(num "$(TZ="$TZ_POSIX" date +%M)")
    need_full=0

    if [ $((min_now - LAST_FETCH)) -ge "$FETCH_EVERY" ]; then
        LAST_FETCH=$min_now
        if wifi_up && get dash.png; then
            if ! cmp -s "$C/dash.png" "$C/shown.png"; then
                cp "$C/dash.png" "$C/shown.png"
                need_full=1
            fi
            # refresh tiles once a day (picks up layout changes)
            [ "$(cat "$C/tiles.day" 2>/dev/null)" != "$(date +%j)" ] && get_tiles && . "$C/layout.env" && need_full=1
        fi
    fi
    [ "$hour" != "$LAST_HOUR" ] && need_full=1

    if [ $need_full -eq 1 ]; then
        full_redraw
        LAST_HOUR=$hour
    elif [ $((minute % 5)) -eq 0 ]; then
        draw_battery
    fi
    draw_clock

    # sleep until the next minute starts
    sec=$(num "$(date +%S)")
    sleep $((60 - sec))
done
