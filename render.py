#!/usr/bin/env python3
"""Render the Kindle desk dashboard.

Outputs (in --out):
  dash.png        full-screen dashboard, clock area left blank (the Kindle draws the time)
  d0.png..d9.png  clock digit tiles, all the same size (colon.png for offline fallback)
  batt_<n>.png    battery tiles, n = 0,10..100, plus batt_<n>_c.png while charging
  layout.env      positions the Kindle script reads (shell format)
  preview.png     what the Kindle will show right now (for checking only)

Usage: python render.py --out out [--sample]
"""
import argparse
import datetime as dt
import json
import os
import urllib.request
from zoneinfo import ZoneInfo

from PIL import Image, ImageDraw, ImageFont

# ---------------------------------------------------------------- settings
CITY = os.environ.get("CITY", "Tokyo")
LAT = float(os.environ.get("LAT", "35.6895"))
LON = float(os.environ.get("LON", "139.6917"))
TZ = os.environ.get("TZ_NAME", "Asia/Tokyo")
W = int(os.environ.get("WIDTH", "1072"))   # Paperwhite 3 (7th gen): 1072 x 1448
H = int(os.environ.get("HEIGHT", "1448"))
FONT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts", "Inter.ttf")

INK, DARK, MID, LIGHT, PAPER = 0, 68, 119, 187, 255  # e-ink has 16 grey levels; keep to multiples of 17
M = 64  # side margin

# Vertical layout
DATE_Y = 92           # centre of the date line
CLOCK_Y, CLOCK_H = 140, 340
DIV1 = 506
NOW_Y = 534           # top of current-weather block
DIV2 = 842
HOURLY_Y = 862
DIV3 = 1096
DAILY_Y = 1116
STATUS_Y = 1392       # centre of the status line
CLOCK_SIZE = 300


def font(size, weight=400):
    f = ImageFont.truetype(FONT, size)
    try:
        f.set_variation_by_axes([min(32, max(14, size)), weight])
    except Exception:
        pass
    return f


# ---------------------------------------------------------------- weather
WMO = {
    0: ("Clear", "sun"), 1: ("Mostly clear", "sun"), 2: ("Partly cloudy", "partly"),
    3: ("Overcast", "cloud"), 45: ("Fog", "fog"), 48: ("Freezing fog", "fog"),
    51: ("Light drizzle", "drizzle"), 53: ("Drizzle", "drizzle"), 55: ("Heavy drizzle", "drizzle"),
    56: ("Freezing drizzle", "drizzle"), 57: ("Freezing drizzle", "drizzle"),
    61: ("Light rain", "rain"), 63: ("Rain", "rain"), 65: ("Heavy rain", "rain"),
    66: ("Freezing rain", "rain"), 67: ("Freezing rain", "rain"),
    71: ("Light snow", "snow"), 73: ("Snow", "snow"), 75: ("Heavy snow", "snow"), 77: ("Snow grains", "snow"),
    80: ("Light showers", "rain"), 81: ("Showers", "rain"), 82: ("Heavy showers", "rain"),
    85: ("Snow showers", "snow"), 86: ("Snow showers", "snow"),
    95: ("Thunderstorm", "storm"), 96: ("Storm, hail", "storm"), 99: ("Storm, hail", "storm"),
}


def fetch_weather():
    url = (
        "https://api.open-meteo.com/v1/forecast"
        f"?latitude={LAT}&longitude={LON}&timezone={TZ.replace('/', '%2F')}&forecast_days=7"
        "&current=temperature_2m,apparent_temperature,relative_humidity_2m,weather_code,wind_speed_10m,is_day"
        "&hourly=temperature_2m,precipitation_probability,weather_code,is_day"
        "&daily=weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max,sunrise,sunset"
    )
    req = urllib.request.Request(url, headers={"User-Agent": "kindle-desk-dashboard"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def sample_weather(now):
    """Offline data for previews."""
    hours = [now.replace(minute=0, second=0, microsecond=0) + dt.timedelta(hours=i) for i in range(48)]
    days = [now.date() + dt.timedelta(days=i) for i in range(7)]
    codes = [2, 3, 61, 0, 1, 80, 3, 71]
    return {
        "current": {"temperature_2m": 11.6, "apparent_temperature": 9.2, "relative_humidity_2m": 58,
                    "weather_code": 2, "wind_speed_10m": 12.4, "is_day": 1},
        "hourly": {"time": [h.strftime("%Y-%m-%dT%H:%M") for h in hours],
                   "temperature_2m": [11 + 4 * ((i % 24) - 12) / 12 for i in range(48)],
                   "precipitation_probability": [(i * 7) % 60 for i in range(48)],
                   "weather_code": [codes[i % len(codes)] for i in range(48)],
                   "is_day": [1 if 7 <= h.hour < 17 else 0 for h in hours]},
        "daily": {"time": [d.isoformat() for d in days],
                  "weather_code": [2, 61, 0, 3, 80, 71, 1],
                  "temperature_2m_max": [14, 12, 15, 13, 11, 6, 12],
                  "temperature_2m_min": [6, 7, 5, 4, 5, 1, 3],
                  "precipitation_probability_max": [10, 80, 0, 20, 60, 70, 5],
                  "sunrise": [f"{d}T06:38" for d in days], "sunset": [f"{d}T16:28" for d in days]},
    }


# ---------------------------------------------------------------- icons (drawn, not fonts)
def _cloud(d, cx, cy, s, fill=PAPER, outline=INK):
    lw = max(3, int(s * 0.06))
    parts = [(-0.26, 0.06, 0.22), (0.02, -0.08, 0.3), (0.28, 0.08, 0.2)]
    base = (cx - s * 0.48, cy + s * 0.02, cx + s * 0.48, cy + s * 0.28)
    for ox, oy, r in parts:  # outline pass
        d.ellipse((cx + (ox - r) * s - lw, cy + (oy - r) * s - lw, cx + (ox + r) * s + lw, cy + (oy + r) * s + lw), fill=outline)
    d.rounded_rectangle((base[0] - lw, base[1] - lw, base[2] + lw, base[3] + lw), radius=s * 0.14 + lw, fill=outline)
    for ox, oy, r in parts:  # fill pass
        d.ellipse((cx + (ox - r) * s, cy + (oy - r) * s, cx + (ox + r) * s, cy + (oy + r) * s), fill=fill)
    d.rounded_rectangle(base, radius=s * 0.14, fill=fill)


def _sun(d, cx, cy, r, rays=True):
    lw = max(3, int(r * 0.16))
    d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=INK, width=lw)
    if rays:
        import math
        for i in range(8):
            a = i * math.pi / 4
            x1, y1 = cx + math.cos(a) * r * 1.45, cy + math.sin(a) * r * 1.45
            x2, y2 = cx + math.cos(a) * r * 1.9, cy + math.sin(a) * r * 1.9
            d.line((x1, y1, x2, y2), fill=INK, width=lw)


def _moon(d, cx, cy, r, bg=PAPER):
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=INK)
    d.ellipse((cx - r * 0.45, cy - r * 1.15, cx + r * 1.55, cy + r * 0.85), fill=bg)


def icon(img, kind, cx, cy, s, day=True):
    """Draw a weather icon centred on (cx, cy) inside an s x s box."""
    d = ImageDraw.Draw(img)
    lw = max(3, int(s * 0.06))
    if kind == "sun":
        if day:
            _sun(d, cx, cy, s * 0.22)
        else:
            _moon(d, cx, cy, s * 0.3)
        return
    if kind == "partly":
        if day:
            _sun(d, cx + s * 0.14, cy - s * 0.14, s * 0.16)
        else:
            _moon(d, cx + s * 0.2, cy - s * 0.2, s * 0.2)
        _cloud(d, cx - s * 0.06, cy + s * 0.12, s * 0.74)
        return
    cloud_y = cy - s * 0.12 if kind in ("rain", "drizzle", "snow", "storm") else cy
    fill = LIGHT if kind in ("rain", "storm") else PAPER
    if kind == "fog":
        _cloud(d, cx, cy - s * 0.12, s * 0.82)
        for i, w in enumerate((0.8, 0.6, 0.7)):
            y = cy + s * (0.24 + i * 0.1)
            d.line((cx - s * w / 2, y, cx + s * w / 2, y), fill=INK, width=lw)
        return
    _cloud(d, cx, cloud_y, s * 0.9, fill=fill)
    below = cy + s * 0.22
    if kind in ("rain", "drizzle"):
        n = 3 if kind == "rain" else 2
        for i in range(n):
            x = cx + (i - (n - 1) / 2) * s * 0.22
            ln = s * (0.2 if kind == "rain" else 0.1)
            d.line((x + s * 0.04, below, x - s * 0.04, below + ln), fill=INK, width=lw)
    elif kind == "snow":
        for i in range(3):
            x = cx + (i - 1) * s * 0.24
            y = below + s * (0.1 if i % 2 else 0.04)
            r = s * 0.09
            for a, b in ((0, 1), (1, 0), (0.7, 0.7), (0.7, -0.7)):
                d.line((x - a * r, y - b * r, x + a * r, y + b * r), fill=INK, width=max(2, lw - 1))
    elif kind == "storm":
        x, y, k = cx, below - s * 0.06, 1.5
        d.polygon([(x + s * 0.06 * k, y), (x - s * 0.1 * k, y + s * 0.16 * k), (x, y + s * 0.16 * k),
                   (x - s * 0.06 * k, y + s * 0.3 * k), (x + s * 0.12 * k, y + s * 0.1 * k),
                   (x + s * 0.02 * k, y + s * 0.1 * k)], fill=INK)


# ---------------------------------------------------------------- helpers
def text(d, xy, s, f, fill=INK, anchor="la"):
    d.text(xy, s, font=f, fill=fill, anchor=anchor)


def fit(d, s, f, maxw):
    if d.textlength(s, font=f) <= maxw:
        return s
    while s and d.textlength(s + "…", font=f) > maxw:
        s = s[:-1]
    return s.rstrip() + "…"


def deg(v):
    return f"{round(v)}°"


# ---------------------------------------------------------------- clock tiles
def clock_geometry():
    f = font(CLOCK_SIZE, 700)
    probe = ImageDraw.Draw(Image.new("L", (10, 10)))
    digit_w = int(max(probe.textlength(str(n), font=f) for n in range(10))) + 4
    colon_w = int(probe.textlength(":", font=f)) + 24
    total = digit_w * 4 + colon_w
    x0 = (W - total) // 2
    xs = [x0, x0 + digit_w, x0 + 2 * digit_w + colon_w, x0 + 3 * digit_w + colon_w]
    return f, digit_w, colon_w, xs


def digit_tile(f, digit_w, ch):
    t = Image.new("L", (digit_w, CLOCK_H), PAPER)
    d = ImageDraw.Draw(t)
    d.text((digit_w / 2, CLOCK_H * 0.84), ch, font=f, fill=INK, anchor="ms")
    return t


def battery_tile(level, charging):
    tw, th = 240, 44
    t = Image.new("L", (tw, th), PAPER)
    d = ImageDraw.Draw(t)
    bx, by, bw, bh = 4, 8, 56, 28
    d.rounded_rectangle((bx, by, bx + bw, by + bh), radius=5, outline=DARK, width=3)
    d.rectangle((bx + bw + 2, by + 8, bx + bw + 6, by + bh - 8), fill=DARK)
    if level > 0:
        d.rectangle((bx + 6, by + 6, bx + 6 + (bw - 12) * level / 100, by + bh - 6), fill=DARK)
    if charging:
        x, y = bx + bw / 2, by + 2
        d.polygon([(x + 4, y), (x - 9, y + 14), (x, y + 14), (x - 4, y + 24), (x + 9, y + 10), (x, y + 10)],
                  fill=PAPER, outline=INK)
    label = f"{level}%" + (" charging" if charging else "")
    text(d, (bx + bw + 18, th / 2), label, font(28, 500), DARK, "lm")
    return t


# ---------------------------------------------------------------- main image
def render_dash(wx, now, colon_x, colon_w):
    img = Image.new("L", (W, H), PAPER)
    d = ImageDraw.Draw(img)

    # date
    text(d, (W / 2, DATE_Y), now.strftime("%A, %-d %B"), font(52, 500), INK, "mm")

    # clock colon (static); digits are drawn by the Kindle
    cf, _, _, _ = clock_geometry()
    d.text((colon_x + colon_w / 2, CLOCK_Y + CLOCK_H * 0.84), ":", font=cf, fill=INK, anchor="ms")

    d.line((M, DIV1, W - M, DIV1), fill=LIGHT, width=3)

    # current conditions
    cur, daily = wx["current"], wx["daily"]
    desc, kind = WMO.get(cur["weather_code"], ("—", "cloud"))
    icon(img, kind, M + 120, NOW_Y + 130, 240, bool(cur.get("is_day", 1)))
    tf = font(184, 600)
    t = deg(cur["temperature_2m"])
    text(d, (M + 270, NOW_Y + 210), t, tf, INK, "ls")
    rx = M + 290 + d.textlength(t, font=tf) + 20
    rw = W - M - rx
    text(d, (rx, NOW_Y + 70), fit(d, desc, font(46, 700), rw), font(46, 700), INK, "ls")
    text(d, (rx, NOW_Y + 130), fit(d, f"Feels like {deg(cur['apparent_temperature'])}", font(36), rw), font(36), DARK, "ls")
    text(d, (rx, NOW_Y + 188), f"H {deg(daily['temperature_2m_max'][0])}   L {deg(daily['temperature_2m_min'][0])}",
         font(36, 600), INK, "ls")

    sunset = daily["sunset"][0][-5:]
    sunrise = daily["sunrise"][1][-5:]  # after sunset, show tomorrow's
    sun_txt = f"Sunset {sunset}" if now.strftime("%H:%M") < sunset else f"Sunrise {sunrise}"
    details = [f"Rain {daily['precipitation_probability_max'][0] or 0}%",
               f"Wind {round(cur['wind_speed_10m'])} km/h",
               f"Humidity {cur['relative_humidity_2m']}%", sun_txt]
    text(d, (W / 2, NOW_Y + 270), "   ·   ".join(details), font(32, 500), DARK, "mm")

    d.line((M, DIV2, W - M, DIV2), fill=LIGHT, width=3)

    # next hours: 6 slots, every 2 hours starting next full hour
    hr = wx["hourly"]
    times = [dt.datetime.fromisoformat(s) for s in hr["time"]]
    start = next(i for i, t in enumerate(times) if t > now.replace(tzinfo=None))
    col = (W - 2 * M) / 6
    for k in range(6):
        i = start + k * 2
        cx = M + col * (k + 0.5)
        text(d, (cx, HOURLY_Y + 30), times[i].strftime("%H:00"), font(30, 500), DARK, "mm")
        _, kd = WMO.get(hr["weather_code"][i], ("", "cloud"))
        icon(img, kd, cx, HOURLY_Y + 100, 96, bool(hr["is_day"][i]))
        text(d, (cx, HOURLY_Y + 178), deg(hr["temperature_2m"][i]), font(42, 600), INK, "mm")
        p = hr["precipitation_probability"][i] or 0
        text(d, (cx, HOURLY_Y + 214), f"{p}%" if p >= 10 else "", font(26, 500), MID, "mm")

    d.line((M, DIV3, W - M, DIV3), fill=LIGHT, width=3)

    # next 5 days (from tomorrow)
    col = (W - 2 * M) / 5
    for k in range(5):
        i = k + 1
        day = dt.date.fromisoformat(daily["time"][i])
        cx = M + col * (k + 0.5)
        text(d, (cx, DAILY_Y + 26), day.strftime("%a"), font(34, 700), INK, "mm")
        _, kd = WMO.get(daily["weather_code"][i], ("", "cloud"))
        icon(img, kd, cx, DAILY_Y + 96, 96)
        hi, lo = deg(daily["temperature_2m_max"][i]), deg(daily["temperature_2m_min"][i])
        text(d, (cx - 6, DAILY_Y + 172), hi, font(36, 600), INK, "rm")
        text(d, (cx + 6, DAILY_Y + 172), lo, font(36, 400), MID, "lm")

    # status line (battery is drawn by the Kindle at the right)
    d.line((M, STATUS_Y - 40, W - M, STATUS_Y - 40), fill=LIGHT, width=2)
    text(d, (M, STATUS_Y), f"{CITY}  ·  weather updated {now.strftime('%H:%M')}", font(28, 500), MID, "lm")
    return img


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="out")
    ap.add_argument("--sample", action="store_true", help="use offline sample weather")
    ap.add_argument("--battery", type=int, default=80, help="battery level shown in preview.png")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)

    now = dt.datetime.now(ZoneInfo(TZ))
    wx = sample_weather(now.replace(tzinfo=None)) if a.sample else fetch_weather()

    cf, digit_w, colon_w, xs = clock_geometry()
    colon_x = xs[1] + digit_w
    dash = render_dash(wx, now, colon_x, colon_w)
    dash.save(os.path.join(a.out, "dash.png"), optimize=True)

    tiles = {str(n): digit_tile(cf, digit_w, str(n)) for n in range(10)}
    for n, t in tiles.items():
        t.save(os.path.join(a.out, f"d{n}.png"), optimize=True)
    colon = Image.new("L", (colon_w, CLOCK_H), PAPER)
    ImageDraw.Draw(colon).text((colon_w / 2, CLOCK_H * 0.84), ":", font=cf, fill=INK, anchor="ms")
    colon.save(os.path.join(a.out, "colon.png"), optimize=True)
    for lvl in range(0, 101, 10):
        battery_tile(lvl, False).save(os.path.join(a.out, f"batt_{lvl}.png"), optimize=True)
        battery_tile(lvl, True).save(os.path.join(a.out, f"batt_{lvl}_c.png"), optimize=True)

    batt_x, batt_y = W - M - 240, STATUS_Y - 22
    with open(os.path.join(a.out, "layout.env"), "w") as fh:
        fh.write(f"CLOCK_Y={CLOCK_Y}\nDIGIT_X=\"{' '.join(map(str, xs))}\"\n"
                 f"COLON_X={colon_x}\nBATT_X={batt_x}\nBATT_Y={batt_y}\nRENDERED=\"{now.isoformat(timespec='minutes')}\"\n")

    # preview = what the Kindle shows
    pv = dash.copy()
    for ch, x in zip(now.strftime("%H%M"), xs):
        pv.paste(tiles[ch], (x, CLOCK_Y))
    pv.paste(battery_tile(round(a.battery, -1), False), (batt_x, batt_y))
    pv.save(os.path.join(a.out, "preview.png"))
    print("rendered", a.out, now.isoformat(timespec="minutes"))


if __name__ == "__main__":
    main()
