#!/bin/sh
# KUAL "Test download": fetches the latest image and shows it once, without hiding the UI.
# Touching the screen afterwards brings the normal Kindle UI back.
EXT="$(cd "$(dirname "$0")/.." && pwd)"
. "$EXT/config.sh"
mkdir -p "$EXT/cache"
sleep 2
if curl -fsSL --max-time 60 -o "$EXT/cache/test.png" "$BASE_URL/dash.png" \
    || curl -kfsSL --max-time 60 -o "$EXT/cache/test.png" "$BASE_URL/dash.png"; then
    eips -f -g "$EXT/cache/test.png"
else
    eips 2 2 "Download failed. Check Wi-Fi and BASE_URL in config.sh"
fi
