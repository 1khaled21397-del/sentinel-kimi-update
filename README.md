# Sentinel-EGX v5.0

[![Python](https://img.shields.io/badge/python-3.10%2B-blue)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Streamlit](https://img.shields.io/badge/Streamlit-FF4B4B?logo=streamlit&logoColor=white)](https://streamlit.io/)
[![yfinance](https://img.shields.io/badge/yfinance-data-green)](https://github.com/ranaroussi/yfinance)

**Honest Technical Setup Finder for the Egyptian Exchange (EGX)**

> No AI predictions. No synthetic data. No fantasy.  
> Just clean data, clear rules, proper risk management, and honest tracking.

---

## What This Tool Does

1. **🔍 Scanner** — Scans 50+ EGX tickers for trend-pullback setups
2. **📈 Trade Setup** — Shows entry zone, stop-loss, target, and position size
3. **📋 Portfolio & Journal** — Tracks every trade, calculates real performance

## What This Tool Does NOT Do

- ❌ Predict stock prices
- ❌ Guarantee profits
- ❌ Replace your judgment
- ❌ Eliminate risk

---

## Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Run the App

```bash
streamlit run main.py
```

### 3. Set Your Account Size

In the sidebar, enter your trading capital and risk preferences.

---

## The Setup Rules (Transparent)

A trade only appears if **ALL** of these are true:

| Rule | Value | Why |
|------|-------|-----|
| Trend | EMA50 > SMA200 | Only trade with the trend |
| RSI | 30–70 | Not overbought, not oversold |
| Volume | ≥ 20-day average | Confirm interest |
| Volatility | 0.5%–5% daily ATR | Not dead, not chaotic |
| Entry | Within 2% of EMA20 | Pullback to trend |
| R/R | ≥ 2:1 | Minimum reward for risk |
| Target | Within 5% of 20-day resistance | Realistic profit target |

**Position Sizing:**
- Risk 1% of account per trade (configurable)
- Max 10% of account in one stock
- Round to EGX lot size (100 shares)

---

## Architecture

```
sentinel-egx/
├── main.py              # Streamlit UI (3 tabs)
├── data_fetcher.py      # yfinance EGX data + SQLite cache
├── technical_engine.py  # Clean TA: EMA, RSI, MACD, ATR, Volume
├── setup_finder.py      # Rule-based setup detection
├── position_sizer.py    # Risk-based position sizing
├── trade_journal.py     # SQLite trade tracking + P&L analytics
├── backtest_engine.py   # Walk-forward backtest
├── config.yaml          # Simple configuration
├── tests/               # Unit tests
└── .github/workflows/   # CI/CD
```

**Deleted from v4.2.2:**
- `ml_forecast.py` — ML price prediction (snake oil)
- `gap_predictor.py` — Gap prediction (impossible)
- `sentiment_scraper.py` — AI sentiment (theater without APIs)
- `regime_detector.py` — Over-engineered (200 SMA is enough)
- `auto_skills.py` — Unvalidated pattern matching
- `overnight_alpha.py` — Arbitrary scoring
- `hedge_engine.py` — Irrelevant for retail
- `sentinel_learning.py` — Self-learning needs 1000+ trades
- `delta_cache.py` — Overkill (simple cache is enough)
- `sentinel_backtest.py` — Duplicate
- `sentinel_reports.py` — Requires Claude API
- `deploy.yml` — Automation without working system

---

## Backtesting

Before risking real money, validate the strategy:

```python
from data_fetcher import fetch_ticker
from technical_engine import compute_indicators
from backtest_engine import backtest_ticker

# Fetch 2 years of data
df = fetch_ticker("COMI.EGX", period="2y")
df = compute_indicators(df)

# Run walk-forward backtest
result = backtest_ticker(df, "COMI.EGX")

print(f"Trades: {result.total_trades}")
print(f"Win Rate: {result.win_rate}%")
print(f"Expectancy: {result.expectancy_pct}% per trade")
print(f"Max Drawdown: {result.max_drawdown_pct}%")
```

**Minimum viable metrics before live trading:**
- Win rate ≥ 35%
- Average R/R ≥ 2:1
- Expectancy > 0
- Max drawdown < 20%

---

## Trade Journal

The journal is the **most important feature**. Most retail traders don't know their real numbers.

**Tracked metrics:**
- Total trades, win rate, losses
- Average win %, average loss %
- Expectancy (must be > 0)
- Profit factor
- Best/worst trades
- Total P&L in EGP

**How to use:**
1. Find a setup in Scanner or Trade Setup
2. Click "Log Trade"
3. When you exit, click "Close Trade" and enter exit price + reason
4. Review your stats weekly

---

## EGX-Specific Features

### T+0 / T+1 Awareness
- T+0 eligible stocks can be sold same day
- T+1 stocks must be held overnight
- Displayed in setup details

### Price Limits
- High/Moderate activity: ±20%
- Low activity: ±5%
- EGX30: ±30%
- Warning if stop is beyond daily limit

---

## Data Source

**Yahoo Finance (free)** — EGX tickers use `.CA` suffix:
- `COMI.EGX` → `COMI.CA`
- `HRHO.EGX` → `HRHO.CA`

Data is cached in SQLite (`sentinel_v5_cache.db`) to avoid repeated API calls.

---

## Contributing

We welcome contributions that improve the tool while keeping it honest and simple.

Please read [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines.

---

## Disclaimer

```
╔══════════════════════════════════════════════════════════════════╗
║  SENTINEL-EGX DISCLAIMER                                        ║
╠══════════════════════════════════════════════════════════════════╣
║  This tool does NOT predict stock prices.                        ║
║  It identifies technical setups based on historical patterns.      ║
║                                                                  ║
║  Past performance of these setups does NOT guarantee future      ║
║  results. The Egyptian stock market can gap, halt, or move       ║
║  against your position unpredictably.                            ║
║                                                                  ║
║  You are responsible for your own trading decisions.             ║
║  Never risk more than you can afford to lose.                    ║
║  Start with paper trading. Prove the edge before using real      ║
║  money.                                                          ║
╚══════════════════════════════════════════════════════════════════╝
```

---

## Version History

| Version | Date | Notes |
|---------|------|-------|
| v4.2.2 | 2025-06 | Over-engineered, synthetic data, silent crashes, non-functional |
| v5.0 | 2025-06 | Stripped to essentials, real data, honest rules, working journal |

---

**Built for honest trading.**
