"""
TradeEasy analysis engine.
Inspired by TauricResearch/TradingAgents: a simplified, deterministic "agent team"
(Technical Analyst, Momentum Analyst, Market-Mood Analyst, Risk Manager) that
debates and produces a rating + trade plan. No LLM API keys needed.
"""
from __future__ import annotations

import math
import time
from dataclasses import dataclass, field

import numpy as np
import pandas as pd
import yfinance as yf

# ---------------------------------------------------------------- caching
_CACHE: dict = {}
_CACHE_TTL = 600  # seconds


def _cache_get(key):
    item = _CACHE.get(key)
    if item and time.time() - item[0] < _CACHE_TTL:
        return item[1]
    return None


def _cache_set(key, value):
    _CACHE[key] = (time.time(), value)
    # keep the cache small
    if len(_CACHE) > 400:
        for k in list(_CACHE.keys())[:100]:
            _CACHE.pop(k, None)


# ---------------------------------------------------------------- data
def fetch_history(ticker: str, period: str = "1y") -> pd.DataFrame:
    ticker = ticker.strip().upper()
    key = ("hist", ticker, period)
    cached = _cache_get(key)
    if cached is not None:
        return cached
    df = yf.Ticker(ticker).history(period=period, auto_adjust=True)
    if df is None or df.empty or "Close" not in df:
        raise ValueError(f"No market data found for '{ticker}'.")
    df = df.dropna(subset=["Close"])
    _cache_set(key, df)
    return df


def fetch_name(ticker: str) -> str:
    key = ("name", ticker)
    cached = _cache_get(key)
    if cached is not None:
        return cached
    name = ticker.upper()
    try:
        import requests
        r = requests.get(
            "https://query2.finance.yahoo.com/v1/finance/search",
            params={"q": ticker, "quotesCount": 5, "newsCount": 0},
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=6,
        )
        for q in r.json().get("quotes", []):
            if q.get("symbol", "").upper() == ticker.upper():
                name = q.get("longname") or q.get("shortname") or name
                break
    except Exception:
        pass
    _cache_set(key, name)
    return name


def fetch_headlines(ticker: str, limit: int = 4) -> list[dict]:
    key = ("news", ticker)
    cached = _cache_get(key)
    if cached is not None:
        return cached
    out = []
    try:
        items = yf.Ticker(ticker).news or []
        for it in items:
            content = it.get("content", {}) if isinstance(it, dict) else {}
            title = content.get("title") or it.get("title")
            if not title:
                continue
            provider = (content.get("provider") or {}).get("displayName") if isinstance(content.get("provider"), dict) else None
            out.append({
                "title": title,
                "source": provider or it.get("publisher") or "News",
            })
            if len(out) >= limit:
                break
    except Exception:
        pass
    _cache_set(key, out)
    return out


def currency_for(ticker: str) -> str:
    t = ticker.upper()
    if t.endswith(".NS") or t.endswith(".BO") or t.startswith("^NSE") or t.startswith("^BSE"):
        return "INR"
    return "USD"


# ---------------------------------------------------------------- indicators
def compute_indicators(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    c = out["Close"]
    out["SMA20"] = c.rolling(20).mean()
    out["SMA50"] = c.rolling(50).mean()
    out["SMA200"] = c.rolling(200).mean()
    out["EMA20"] = c.ewm(span=20, adjust=False).mean()

    delta = c.diff()
    gain = delta.clip(lower=0)
    loss = (-delta.clip(upper=0))
    avg_gain = gain.ewm(alpha=1 / 14, min_periods=14).mean()
    avg_loss = loss.ewm(alpha=1 / 14, min_periods=14).mean()
    rs = avg_gain / avg_loss.replace(0, np.nan)
    out["RSI"] = (100 - 100 / (1 + rs)).fillna(50)

    ema12 = c.ewm(span=12, adjust=False).mean()
    ema26 = c.ewm(span=26, adjust=False).mean()
    out["MACD"] = ema12 - ema26
    out["MACD_SIGNAL"] = out["MACD"].ewm(span=9, adjust=False).mean()
    out["MACD_HIST"] = out["MACD"] - out["MACD_SIGNAL"]

    out["BB_MID"] = c.rolling(20).mean()
    bb_std = c.rolling(20).std()
    out["BB_UPPER"] = out["BB_MID"] + 2 * bb_std
    out["BB_LOWER"] = out["BB_MID"] - 2 * bb_std

    prev_close = c.shift(1)
    tr = pd.concat(
        [
            out["High"] - out["Low"],
            (out["High"] - prev_close).abs(),
            (out["Low"] - prev_close).abs(),
        ],
        axis=1,
    ).max(axis=1)
    out["ATR"] = tr.ewm(alpha=1 / 14, min_periods=14).mean()
    return out


# ---------------------------------------------------------------- "analysts"
@dataclass
class AnalystReport:
    name: str
    emoji: str
    score: float  # -2 .. +2 (directional view)
    stance: str
    bullets: list = field(default_factory=list)


def _stance(score: float) -> str:
    if score >= 1.3:
        return "Very Bullish"
    if score >= 0.5:
        return "Bullish"
    if score > -0.5:
        return "Neutral"
    if score > -1.3:
        return "Bearish"
    return "Very Bearish"


def technical_analyst(ind: pd.DataFrame) -> AnalystReport:
    last = ind.iloc[-1]
    close = float(last["Close"])
    s20, s50, s200 = last.get("SMA20"), last.get("SMA50"), last.get("SMA200")
    score = 0.0
    bullets = []

    if pd.notna(s50):
        if close > s50:
            score += 0.7
            bullets.append(f"Price ({{c}}) is above its 50-day average ({{sma50}}) — short-term trend is up.")
        else:
            score -= 0.7
            bullets.append(f"Price ({{c}}) is below its 50-day average ({{sma50}}) — short-term trend is down.")
    if pd.notna(s200):
        if close > s200:
            score += 0.7
            bullets.append(f"Price is above the 200-day average ({{sma200}}) — the long-term trend is up.")
        else:
            score -= 0.7
            bullets.append(f"Price is below the 200-day average ({{sma200}}) — the long-term trend is down.")
    if pd.notna(s50) and pd.notna(s200):
        if s50 > s200:
            score += 0.6
            bullets.append("50-day average is above the 200-day average (golden-cross regime).")
        else:
            score -= 0.6
            bullets.append("50-day average is below the 200-day average (death-cross regime).")

    # slope of SMA50
    if len(ind) > 25 and pd.notna(ind["SMA50"].iloc[-1]) and pd.notna(ind["SMA50"].iloc[-21]):
        slope = (float(ind["SMA50"].iloc[-1]) - float(ind["SMA50"].iloc[-21])) / float(ind["SMA50"].iloc[-21]) * 100
        word = "rising" if slope > 0 else "falling"
        bullets.append(f"The 50-day average is {word} ({slope:+.1f}% over the last month).")

    score = max(-2.0, min(2.0, score))
    fmt = {
        "c": f"{close:,.2f}",
        "sma50": f"{float(s50):,.2f}" if pd.notna(s50) else "n/a",
        "sma200": f"{float(s200):,.2f}" if pd.notna(s200) else "n/a",
    }
    bullets = [b.format(**fmt) for b in bullets]
    return AnalystReport("Technical Analyst", "📈", score, _stance(score), bullets)


def momentum_analyst(ind: pd.DataFrame) -> AnalystReport:
    last = ind.iloc[-1]
    rsi = float(last["RSI"])
    hist = float(last["MACD_HIST"])
    close = float(last["Close"])
    roc = (close / float(ind["Close"].iloc[-21]) - 1) * 100 if len(ind) > 21 else 0.0

    score = 0.0
    bullets = []

    if rsi >= 55:
        score += 0.8
        bullets.append(f"RSI is {rsi:.0f} — momentum is in the bullish zone (55–70).")
    elif rsi > 70:
        bullets.append(f"RSI is {rsi:.0f} — overbought. Momentum is strong but a pullback is possible.")
    elif rsi >= 45:
        bullets.append(f"RSI is {rsi:.0f} — momentum is neutral.")
    elif rsi >= 35:
        score -= 0.8
        bullets.append(f"RSI is {rsi:.0f} — momentum is weak.")
    else:
        score -= 1.0
        bullets.append(f"RSI is {rsi:.0f} — oversold. Selling pressure has been heavy.")

    if hist > 0:
        score += 0.7
        bullets.append("MACD is above its signal line — momentum is turning positive.")
    else:
        score -= 0.7
        bullets.append("MACD is below its signal line — momentum is negative.")

    if roc > 0:
        score += 0.5
        bullets.append(f"Return over the last month is {roc:+.1f}%.")
    else:
        score -= 0.5
        bullets.append(f"Return over the last month is {roc:+.1f}%.")

    score = max(-2.0, min(2.0, score))
    return AnalystReport("Momentum Analyst", "⚡", score, _stance(score), bullets)


def mood_analyst(ind: pd.DataFrame, ticker: str) -> AnalystReport:
    close = float(ind["Close"].iloc[-1])
    hi52 = float(ind["High"].max())
    lo52 = float(ind["Low"].min())
    off_high = (1 - close / hi52) * 100 if hi52 else 0.0
    vol = ind["Volume"]
    vol20 = float(vol.tail(20).mean()) if vol is not None and len(vol) else 0.0
    vol50 = float(vol.tail(50).mean()) if vol is not None and len(vol) else 0.0
    atr_pct = float(ind["ATR"].iloc[-1]) / close * 100 if close else 0.0

    score = 0.0
    bullets = []

    if off_high <= 5:
        score += 1.0
        bullets.append(f"Trading within {off_high:.1f}% of its 52-week high — the market is bidding this up.")
    elif off_high <= 15:
        score += 0.3
        bullets.append(f"{off_high:.1f}% below the 52-week high — healthy consolidation.")
    elif off_high <= 30:
        score -= 0.5
        bullets.append(f"{off_high:.1f}% below the 52-week high — sentiment has cooled off.")
    else:
        score -= 1.0
        bullets.append(f"{off_high:.1f}% below the 52-week high — the market has been avoiding this one.")

    if vol20 and vol50 and vol20 > vol50 * 1.1:
        if ind["Close"].iloc[-1] > ind["Close"].iloc[-20]:
            score += 0.6
            bullets.append("Volume is rising along with price — buyers are actively participating.")
        else:
            score -= 0.6
            bullets.append("Volume is rising while price falls — selling pressure is real.")
    else:
        bullets.append("Volume is steady — no crowd surge either way.")

    if atr_pct < 2.5:
        score += 0.4
        bullets.append(f"Volatility is low ({atr_pct:.1f}% daily range) — a calmer ride.")
    elif atr_pct > 5:
        score -= 0.4
        bullets.append(f"Volatility is high ({atr_pct:.1f}% daily range) — expect big daily swings.")

    headlines = fetch_headlines(ticker, 3)
    if headlines:
        bullets.append("Recent headlines: " + "; ".join(h["title"][:90] for h in headlines[:2]) + ".")

    score = max(-2.0, min(2.0, score))
    return AnalystReport("Market-Mood Analyst", "🧠", score, _stance(score), bullets)


def risk_analyst(ind: pd.DataFrame) -> AnalystReport:
    last = ind.iloc[-1]
    close = float(last["Close"])
    atr_pct = float(last["ATR"]) / close * 100 if close else 0.0
    hi52 = float(ind["High"].max())
    drawdown = (1 - close / hi52) * 100 if hi52 else 0.0
    bb_width = (float(last["BB_UPPER"]) - float(last["BB_LOWER"])) / close * 100 if close else 0.0

    score = 0.0  # higher = safer
    bullets = [f"Daily volatility (ATR) is {atr_pct:.1f}% of price."]
    if atr_pct < 2.5:
        score += 1.0
        bullets.append("Risk level: LOW — suitable for normal position sizes.")
    elif atr_pct < 5:
        score += 0.2
        bullets.append("Risk level: MODERATE — keep position sizes reasonable.")
    else:
        score -= 1.0
        bullets.append("Risk level: HIGH — cut position size to half or less.")
    if drawdown > 30:
        score -= 0.6
        bullets.append(f"Already {drawdown:.0f}% off the high — catching a falling knife is a real risk.")
    if bb_width > 18:
        score -= 0.3
        bullets.append("Price bands are very wide — stop-losses may get hit by noise.")
    bullets.append("Suggested rule: risk at most 1% of your capital on this trade.")
    score = max(-2.0, min(2.0, score))
    return AnalystReport("Risk Manager", "🛡️", score, _stance(score), bullets)


# ---------------------------------------------------------------- verdict
def build_trade_plan(rating: str, ind: pd.DataFrame, capital: float, currency: str) -> dict:
    close = float(ind["Close"].iloc[-1])
    atr = float(ind["ATR"].iloc[-1])
    sym = "₹" if currency == "INR" else "$"
    plan = {"direction": "none", "entry": close, "stop": None, "target1": None,
            "target2": None, "qty": 0, "risk_amount": 0.0, "deployed": 0.0,
            "rr": "1:2", "currency": currency, "symbol": sym, "capital": capital}

    if rating in ("Strong Buy", "Buy"):
        stop = close - max(2.0 * atr, 0.035 * close)
        risk = close - stop
        plan.update(direction="long", stop=stop, target1=close + 2 * risk,
                    target2=close + 3 * risk, risk_amount=capital * 0.01)
        qty = math.floor((capital * 0.01) / risk) if risk > 0 else 0
        deployed = qty * close
        if deployed > capital * 0.6 and qty > 0:
            qty = math.floor((capital * 0.6) / close)
            deployed = qty * close
        plan.update(qty=qty, deployed=deployed)
    elif rating in ("Strong Sell", "Sell"):
        cover = close + max(2.0 * atr, 0.035 * close)
        plan.update(direction="exit", stop=cover, target1=close - 2 * (cover - close),
                    target2=None, qty=0, risk_amount=0.0)
    else:
        plan["stop"] = close - 2 * atr
        plan["target1"] = close + 2 * atr
    return plan


def analyze(ticker: str, capital: float = 100000.0, period: str = "1y") -> dict:
    ticker = ticker.strip().upper()
    df = fetch_history(ticker, period)
    ind = compute_indicators(df)
    name = fetch_name(ticker)
    cur = currency_for(ticker)

    tech = technical_analyst(ind)
    momo = momentum_analyst(ind)
    mood = mood_analyst(ind, ticker)
    risk = risk_analyst(ind)

    # weighted aggregate (risk manager modulates confidence, not direction)
    agg = 0.35 * tech.score + 0.30 * momo.score + 0.35 * mood.score
    agg = max(-2.0, min(2.0, agg))

    if agg >= 1.1:
        rating = "Strong Buy"
    elif agg >= 0.4:
        rating = "Buy"
    elif agg > -0.4:
        rating = "Hold"
    elif agg > -1.1:
        rating = "Sell"
    else:
        rating = "Strong Sell"

    scores = [tech.score, momo.score, mood.score]
    same_sign = all(s > 0 for s in scores) or all(s < 0 for s in scores)
    conf = 50 + 18 * abs(agg) + (8 if same_sign else 0) + 6 * max(0.0, risk.score) / 2
    if len(df) < 200:
        conf -= 6
    conf = int(max(20, min(93, conf)))

    last = ind.iloc[-1]
    close = float(last["Close"])
    prev = float(ind["Close"].iloc[-2]) if len(ind) > 1 else close
    change_pct = (close / prev - 1) * 100 if prev else 0.0

    # Bull / Bear debate
    bulls, bears = [], []
    for rep in (tech, momo, mood):
        for b in rep.bullets:
            (bulls if rep.score > 0.2 else bears if rep.score < -0.2 else []).append(b)
    if not bulls:
        bulls = ["No strongly positive signals right now — patience may pay off."]
    if not bears:
        bears = ["No major red flags in the data — but no asset rises in a straight line."]
    bull_case = {
        "title": f"Bull case: why it could rise",
        "points": bulls[:4],
    }
    bear_case = {
        "title": f"Bear case: what could go wrong",
        "points": bears[:4],
    }

    plan = build_trade_plan(rating, ind, capital, cur)

    # chart series (last 260 trading days)
    chart = {
        "dates": [d.strftime("%Y-%m-%d") for d in ind.index[-260:]],
        "close": [round(float(v), 2) for v in ind["Close"].tail(260)],
        "sma20": [None if pd.isna(v) else round(float(v), 2) for v in ind["SMA20"].tail(260)],
        "sma50": [None if pd.isna(v) else round(float(v), 2) for v in ind["SMA50"].tail(260)],
    }

    headlines = fetch_headlines(ticker, 4)

    return {
        "ticker": ticker,
        "name": name,
        "currency": cur,
        "symbol": "₹" if cur == "INR" else "$",
        "price": round(close, 2),
        "change_pct": round(change_pct, 2),
        "rating": rating,
        "score": round(agg, 2),
        "confidence": conf,
        "rsi": round(float(last["RSI"]), 1),
        "hi52": round(float(ind["High"].max()), 2),
        "lo52": round(float(ind["Low"].min()), 2),
        "analysts": [
            {"name": a.name, "emoji": a.emoji, "score": round(a.score, 2),
             "stance": a.stance, "bullets": a.bullets}
            for a in (tech, momo, mood, risk)
        ],
        "bull": bull_case,
        "bear": bear_case,
        "plan": plan,
        "chart": chart,
        "headlines": headlines,
        "as_of": str(ind.index[-1].date()),
    }


def quick_scan(tickers: list[str]) -> list[dict]:
    results = []
    for t in tickers:
        try:
            df = fetch_history(t, "6mo")
            ind = compute_indicators(df)
            last = ind.iloc[-1]
            close = float(last["Close"])
            prev = float(ind["Close"].iloc[-2]) if len(ind) > 1 else close
            tech = technical_analyst(ind)
            momo = momentum_analyst(ind)
            mood = mood_analyst(ind, t)
            agg = max(-2.0, min(2.0, 0.35 * tech.score + 0.30 * momo.score + 0.35 * mood.score))
            if agg >= 1.1:
                rating = "Strong Buy"
            elif agg >= 0.4:
                rating = "Buy"
            elif agg > -0.4:
                rating = "Hold"
            elif agg > -1.1:
                rating = "Sell"
            else:
                rating = "Strong Sell"
            results.append({
                "ticker": t.upper(),
                "price": round(close, 2),
                "change_pct": round((close / prev - 1) * 100, 2) if prev else 0.0,
                "rsi": round(float(last["RSI"]), 1),
                "score": round(agg, 2),
                "rating": rating,
                "symbol": "₹" if currency_for(t) == "INR" else "$",
            })
        except Exception as e:
            results.append({"ticker": t.upper(), "error": str(e)[:80]})
    return results
