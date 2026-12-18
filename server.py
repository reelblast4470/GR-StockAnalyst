"""TradeEasy — a simple trading assistant. Flask API + static UI."""
from __future__ import annotations

import concurrent.futures as cf
import os

import requests
from flask import Flask, jsonify, request, send_from_directory

import analysis

app = Flask(__name__, static_folder="static", static_url_path="/static")

WATCHLIST = [
    "RELIANCE.NS", "TCS.NS", "HDFCBANK.NS", "INFY.NS", "MARUTI.NS", "SBIN.NS",
    "AAPL", "NVDA", "MSFT", "BTC-USD",
]

INDICES = [
    ("^NSEI", "NIFTY 50"), ("^BSESN", "SENSEX"), ("^GSPC", "S&P 500"),
    ("^IXIC", "NASDAQ"), ("^DJI", "DOW JONES"),
]

_indices_cache = {"ts": 0, "data": []}


@app.get("/")
def index():
    return send_from_directory(".", "index.html")


@app.get("/sw.js")
def service_worker():
    return send_from_directory(".", "sw.js")


@app.get("/manifest.webmanifest")
def manifest():
    return send_from_directory("static", "manifest.webmanifest")


@app.get("/api/analyze")
def api_analyze():
    ticker = (request.args.get("ticker") or "").strip()
    if not ticker:
        return jsonify({"error": "Please enter a symbol, e.g. RELIANCE.NS or AAPL"}), 400
    try:
        capital = float(request.args.get("capital", 100000))
    except ValueError:
        capital = 100000.0
    try:
        return jsonify(analysis.analyze(ticker, capital=capital))
    except Exception as e:
        return jsonify({"error": f"We couldn't analyze '{ticker}'. {str(e)[:160]}"}), 404


@app.get("/api/scan")
def api_scan():
    tickers = request.args.get("tickers")
    tickers = [t.strip() for t in tickers.split(",") if t.strip()] if tickers else WATCHLIST
    tickers = tickers[:12]
    with cf.ThreadPoolExecutor(max_workers=5) as ex:
        results = list(ex.map(analysis.quick_scan, [[t] for t in tickers]))
    flat = [r for sub in results for r in sub]
    return jsonify({"results": flat})


@app.get("/api/indices")
def api_indices():
    import time
    if time.time() - _indices_cache["ts"] < 300 and _indices_cache["data"]:
        return jsonify({"results": _indices_cache["data"]})
    out = []
    for sym, name in INDICES:
        try:
            df = analysis.fetch_history(sym, "5d")
            close = float(df["Close"].iloc[-1])
            prev = float(df["Close"].iloc[-2]) if len(df) > 1 else close
            out.append({"symbol": sym, "name": name, "value": round(close, 2),
                        "change_pct": round((close / prev - 1) * 100, 2)})
        except Exception:
            out.append({"symbol": sym, "name": name, "value": None, "change_pct": 0.0})
    _indices_cache.update(ts=time.time(), data=out)
    return jsonify({"results": out})


@app.get("/api/search")
def api_search():
    q = (request.args.get("q") or "").strip()
    if len(q) < 2:
        return jsonify({"results": []})
    try:
        r = requests.get(
            "https://query2.finance.yahoo.com/v1/finance/search",
            params={"q": q, "quotesCount": 8, "newsCount": 0},
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=6,
        )
        results = []
        for item in r.json().get("quotes", []):
            sym = item.get("symbol")
            if not sym:
                continue
            results.append({
                "symbol": sym,
                "name": item.get("longname") or item.get("shortname") or sym,
                "exchange": item.get("exchDisp") or "",
                "type": item.get("quoteType") or "",
            })
        return jsonify({"results": results})
    except Exception:
        return jsonify({"results": []})


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8000))
    app.run(host="0.0.0.0", port=port, threaded=True)
