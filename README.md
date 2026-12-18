# TradeEasy — Your Pocket Trading Desk

> **Repo:** [github.com/reelblast4470/GR-StockAnalyst](https://github.com/reelblast4470/GR-StockAnalyst)

A **zero-setup, free trading assistant** inspired by TauricResearch's TradingAgents framework.
Type any stock (Indian or US), crypto, or index → get an instant **Buy / Hold / Sell verdict**, a
bull-vs-bear debate, and a complete trade plan (entry, stop-loss, targets, position size).

## Why

[TradingAgents](https://github.com/TauricResearch/TradingAgents) is brilliant — a multi-agent LLM
trading firm (analysts → debate → trader → risk desk → portfolio manager). But it needs API keys,
makes 15+ LLM calls per analysis, takes minutes per stock and is research-oriented.

TradeEasy keeps the **same winning structure** but runs on **real market data + transparent rules**:

| TradingAgents | TradeEasy |
|---|---|
| 4 LLM analysts | 4 live-data analysts (Technical, Momentum, Market-Mood, Risk) |
| Bull vs Bear LLM debate | Auto-generated debate from the actual numbers |
| Trader + Portfolio Manager | Deterministic rating: Strong Buy → Strong Sell + confidence |
| Risk management team | Entry / stop-loss / targets / qty sized to **your** capital (1% risk rule) |
| minutes + API cost | **instant + free** |

## Features

- 🔍 Search **any symbol** — `RELIANCE.NS`, `TCS.NS`, `AAPL`, `BTC-USD`, `^NSEI`… with autocomplete
- 📊 Live price chart with 20/50-day moving averages (hover crosshair)
- 🤖 Four analyst agents, each with its own stance and reasoning
- ⚖️ Bull vs Bear debate panel
- 🎯 Complete trade plan: entry, stop-loss, 2 targets, quantity, risk amount for your capital
- 🔎 Quick-scan table of popular Indian + US stocks + crypto, ranked with verdicts
- 🌐 Market pulse: NIFTY 50, SENSEX, S&P 500, NASDAQ, DOW
- 📰 Latest headlines per stock

## Run it (2 commands)

```bash
pip install -r requirements.txt
python3 server.py
```

Open **http://localhost:8000** — that's it.

## 📱 Use it 24×7 on Android

See **[ANDROID-GUIDE.md](ANDROID-GUIDE.md)** — deploy free on Render (5 min) and install
TradeEasy as a home-screen app, or run it inside your phone with Termux. The app is a full
PWA (installable, offline-tolerant, own icon). Deployment files included: `render.yaml`
(Render one-click Blueprint), `Procfile`, `requirements.txt`, `Dockerfile`, `install_termux.sh`.

## Note on data

Market data comes from Yahoo Finance via `yfinance` (free, no key; may be delayed a few minutes).
Analysis is rule-based and fully transparent — every number on screen comes from live price/volume.

## Disclaimer

Educational tool only — **not financial advice**. Markets involve risk; never trade money you
cannot afford to lose. Inspired by TauricResearch/TradingAgents (Apache-2.0).
