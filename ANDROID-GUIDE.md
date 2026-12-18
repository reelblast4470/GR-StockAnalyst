# 📱 TradeEasy on Your Android Phone — 24×7 Setup Guide

Three ways to use TradeEasy on your phone, from "right now" to "forever":

| | Where it runs | Cost | Works 24×7? | Difficulty |
|---|---|---|---|---|
| **Quick try** | This chat's live preview | Free | ❌ Only while this session is open | None |
| **Option A ⭐ (recommended)** | Free cloud (Render.com) + install as app | Free | ✅ Yes — with ~1 min wake-up after idle | Easy (~5 min) |
| **Option B** | Inside your phone (Termux) | Free | ✅ Yes — while phone is on | Medium (~10 min) |

Both options end the same way: **TradeEasy gets its own icon on your home screen and opens like a normal Android app.**

---

## ⭐ Option A — Free cloud hosting (recommended)

Your app lives on the internet, so it works **from any phone, any time** — even if this chat is closed.

### Step 1 — Put the code on GitHub (5 minutes, once)

1. Go to **[github.com](https://github.com)** → sign up (free) → verify your email.
2. Click **➕ (top right) → "New repository"**.
3. Name it `tradeeasy`, keep it **Public**, click **"Create repository"**.
4. Click **"uploading an existing file"** link on the quick-setup page.
5. **Drag the entire contents of the `tradeeasy` folder** from your computer into the box
   (server.py, analysis.py, index.html, sw.js, requirements.txt, Procfile, render.yaml,
   Dockerfile, install_termux.sh, README.md, ANDROID-GUIDE.md, and the `static` folder).
6. Click **"Commit changes"**.

### Step 2 — Deploy on Render (3 minutes, once)

1. Go to **[render.com](https://render.com)** → **Get Started for Free** → sign in **with GitHub**.
2. Click **New + → "Blueprint"** (it reads the `render.yaml` file automatically).
3. Select your `tradeeasy` repository → **Apply**.
4. Wait ~2 minutes for the build. Render gives you a permanent URL like
   **`https://tradeeasy.onrender.com`** 🎉
   *(Free plan = no credit card needed. If the name is taken, rename the service to e.g. `tradeeasy-yourname`.)*

### Step 3 — Install it on your phone (1 minute)

1. Open **Chrome** on your Android phone and go to your `tradeeasy.onrender.com` URL.
2. Tap the **⋮ menu** (top right) → **"Install app"** (or "Add to Home screen").
3. Confirm — the **TradeEasy icon** (green chart 📈) appears on your home screen.
4. Tap it whenever you want to check a stock. It opens full-screen like a real app.

### What to expect from the free plan

- ✅ It is **online 24×7** and always at the same URL.
- ⏳ After **15 minutes with nobody opening it**, Render puts it to sleep. The first tap of
  the day shows a "waking up" page for **up to ~1 minute**, then it's instant again.
- 💰 If that ever annoys you, Render's **Starter plan ($7/month)** never sleeps. (Fly.io
  starts ~$2.19/month.) Totally optional.
- 📊 The free plan includes 5 GB bandwidth/month — that's tens of thousands of stock checks.
  Your phone's own data plan is the bigger cost (each check is roughly one web page load).

---

## 🔋 Option B — Run it *inside* your phone with Termux (no cloud, no signup)

The app runs on the phone itself. Works 24×7 as long as the phone is on and has internet.

### Step 1 — Install Termux the *right* way

⚠️ **Do NOT install Termux from the Google Play Store** (that version is outdated and broken).

1. Install **F-Droid** (app store for open-source apps) from **[f-droid.org](https://f-droid.org)**.
2. Open F-Droid → search **Termux** → Install.
   *(Also install **Termux:Boot** from F-Droid — you'll use it in Step 4.)*

### Step 2 — Get the code onto the phone

Easiest: use the same GitHub repo you made in Option A (or make one just for this):

```bash
pkg update && pkg upgrade
pkg install git
git clone https://github.com/YOUR-USERNAME/tradeeasy.git
cd tradeeasy
```

### Step 3 — Install and run

```bash
bash install_termux.sh     # installs Python + all libraries (5-10 min)
python server.py           # start TradeEasy
```

Open **Chrome** on the phone → go to **`http://localhost:8000`** → **⋮ → "Install app"**.
Done — the TradeEasy icon is now on your home screen. 🎉

### Step 4 — Keep it alive 24×7 (important!)

Android tries to sleep background apps. Make Termux immortal:

1. **Wake lock** — every time before you close Termux, run:
   ```bash
   termux-wake-lock
   ```
   (If it says command not found: `pkg install termux-api`, and make sure the separate
   **Termux:API** app from F-Droid is installed.)
2. **Stop Android from killing it** — Phone **Settings → Apps → Termux → Battery →
   "Unrestricted"** (or "Don't optimize").
3. **Auto-start after reboot** — create the boot script (needs **Termux:Boot**):
   ```bash
   mkdir -p ~/.termux/boot
   echo -e '#!/data/data/com.termux/files/usr/bin/bash\ntermux-wake-lock\ncd ~/tradeeasy && python server.py' > ~/.termux/boot/start-tradeeasy.sh
   chmod +x ~/.termux/boot/start-tradeeasy.sh
   ```
   Now TradeEasy starts itself every time the phone restarts.

### Troubleshooting (Option B)

| Problem | Fix |
|---|---|
| `pip install` fails building something | Normal on Android — that's why `install_termux.sh` uses Termux's own prebuilt packages. Re-run the script; avoid installing pandas/numpy with plain pip. |
| "Package not found" errors in `pkg` | You have the Play Store Termux. Uninstall it and reinstall from F-Droid. |
| App shows old data / can't reach server | The server stopped. In Termux: `cd ~/tradeeasy && python server.py` again. |
| Page opens but looks broken | Force-refresh Chrome (⋮ → refresh), or close the installed app fully and reopen. |

---

## 💡 Tips once it's installed

- **Type a name, not a code** — the search box understands "Reliance", "Tata", "Apple", "Bitcoin".
- **Set your capital** (top box) — the Risk Manager sizes every trade to it with the 1% rule.
- **Tap any row in Quick Scan** to instantly analyze that stock.
- **Indian stocks** end in `.NS` (NSE) or `.BO` (BSE) — e.g. `SBIN.NS`. US stocks are just `AAPL`, `NVDA`…

## ❓ FAQ

**Is it really free?** Yes — Render's free tier and Termux are both free. Market data comes
from Yahoo Finance (free, no API key). Optional paid upgrades exist only if you want
instant wake-ups.

**Is my money involved?** No. TradeEasy never connects to a broker — it only *analyzes* and
suggests plans. You place trades yourself through your broker (Zerodha, Groww, Upstox…).

**Can I use it on iPhone too?** Option A works on iPhone (Safari → Share → Add to Home
Screen). Option B is Android-only.

**Does it need to be on the same Wi-Fi?** Option A: no — works on mobile data anywhere.
Option B: the app runs on the phone itself, so it works anywhere the phone has internet.

---
*Educational tool — not financial advice. Never risk money you cannot afford to lose.*
