#!/bin/sh
# KUAL "Start dashboard": launches run.sh detached from KUAL, which is about to close.
EXT="$(cd "$(dirname "$0")/.." && pwd)"
if command -v setsid >/dev/null 2>&1; then
    setsid sh "$EXT/bin/run.sh" >/dev/null 2>&1 < /dev/null &
else
    nohup sh "$EXT/bin/run.sh" >/dev/null 2>&1 < /dev/null &
fi
