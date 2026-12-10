# Kindle Desk Dashboard

A desk clock + Tokyo weather dashboard for a jailbroken **Kindle Paperwhite 3 (7th gen, 1072×1448)**.

How it works:

- **GitHub Actions** (free) runs `render.py` every 15 minutes. It pulls the weather from
  [Open-Meteo](https://open-meteo.com) (no API key), draws the dashboard as a greyscale PNG and
  publishes it to the `kindle` branch of this repo.
- **The Kindle** downloads that image every 5 minutes and draws the **clock itself every minute**
  (only the digits that changed, so it doesn't flash). Battery level is drawn by the Kindle too.
  A full refresh once an hour clears e-ink ghosting.

```
GitHub Actions ──(every 15 min)──> kindle branch: dash.png, d0–d9.png, batt_*.png, layout.env
                                              │
Kindle ──(every 5 min, Wi-Fi)─────────────────┘   + clock digits every minute
```

## 1. Put it on GitHub

1. Create a **public** repo called `kindle-dash` (public = Actions minutes are free and the Kindle
   can download without a token).
2. Push this folder to its `main` branch.
3. In the repo: **Actions → Render Kindle dashboard → Run workflow**. After ~1 minute a `kindle`
   branch appears containing `dash.png`.
4. Check it in a browser:
   `https://raw.githubusercontent.com/<your-github-name>/kindle-dash/kindle/dash.png`

> GitHub pauses scheduled workflows in a repo with no activity for 60 days and emails you.
> If the weather stops updating, open the Actions tab and click **Enable workflow**.

## 2. Set up the Kindle

Works with a WinterBreak jailbreak (scriptlets in the Library); KUAL is optional.

1. `kindle/extensions/deskdash/config.sh` already points at this repo's `kindle` branch.
2. Plug the Kindle into your Mac and copy:
   - `kindle/extensions/deskdash` → the Kindle's `extensions/` folder
   - `kindle/documents/Desk Dashboard.sh` → the Kindle's `documents/` folder
3. Eject, connect the Kindle to Wi-Fi.
4. In the Library, tap **Desk Dashboard**. The Kindle UI disappears and the dashboard takes over.
   (With KUAL installed you can also use **KUAL → Desk Dashboard**, including a one-off *Test download*.)

**To exit:** press the power button or tap the screen; the normal Kindle UI comes back in a few seconds.
`dash.log` records which one it saw (`exit by: ...`).
If that ever doesn't work, hold the power button for ~20 seconds to restart the Kindle;
the dashboard doesn't start on its own after a restart.

**Power:** Wi-Fi stays on and the screen updates every minute, so the battery lasts roughly
a day or two. On a desk, keep it plugged in.

Logs are in `extensions/deskdash/dash.log` on the Kindle.

## Change things

| What | Where |
|---|---|
| City / coordinates / timezone for the weather | `CITY`, `LAT`, `LON`, `TZ_NAME` env vars in `.github/workflows/render.yml` (defaults: Tokyo) |
| Clock timezone on the Kindle | `TZ_POSIX` in `config.sh` (`JST-9` = Japan) |
| Layout, fonts, icons | `render.py` (positions at the top of the file) |
| Other Kindle models | `WIDTH` / `HEIGHT` env vars (e.g. 758×1024 for Paperwhite 1/2) |

To use another city, add an `env:` block to the render step, for example:

```yaml
      - run: python render.py --out out
        env:
          CITY: Guwahati
          LAT: "26.1445"
          LON: "91.7362"
          TZ_NAME: Asia/Kolkata
```

## Preview on your Mac

```bash
python3 -m venv .venv && .venv/bin/pip install pillow==11.0.0
```

```bash
.venv/bin/python render.py --out out
```

Open `out/preview.png` to see exactly what the Kindle will show (add `--sample` to work offline).

## Credits

Font: [Inter](https://github.com/rsms/inter) by Rasmus Andersson, SIL Open Font License 1.1.
Weather: [Open-Meteo](https://open-meteo.com), CC BY 4.0.
