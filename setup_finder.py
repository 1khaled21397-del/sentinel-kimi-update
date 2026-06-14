"""
Sentinel-EGX v5.0 — Setup Finder
=================================
Rule-based setup detection. No ML. No prediction.
A setup is valid only if ALL rules pass.
Returns: entry zone, stop, target, position size, R/R.
"""

import pandas as pd
import numpy as np
from typing import Optional, Dict, List
from dataclasses import dataclass


# --- Setup Rules (tunable, transparent) ---
SETUP_CONFIG = {
    "min_bars": 200,                    # Need 200 days for 200 SMA
    "rsi_min": 30.0,                   # Not oversold (avoid falling knives)
    "rsi_max": 70.0,                   # Not overbought
    "min_volume_ratio": 1.0,           # Volume >= 20-day average
    "min_atr_pct": 0.5,                # Stock moves at least 0.5% daily
    "max_atr_pct": 5.0,                # But not more than 5% (too volatile)
    "max_entry_distance_pct": 2.0,     # Entry zone within 2% of current price
    "min_rr": 2.0,                     # Minimum risk/reward ratio
    "atr_stop_multiplier": 1.5,       # Stop = entry - 1.5x ATR
    "target_rr": 2.5,                  # Target = entry + 2.5x risk
    "lot_size": 100,                   # EGX standard lot
    "default_account_egp": 100_000,
    "risk_per_trade_pct": 1.0,         # Risk 1% of account per trade
    "max_position_pct": 10.0,          # Max 10% of account in one stock
}


@dataclass
class SetupResult:
    ticker: str
    date: str
    setup_type: str
    current_price: float
    entry_low: float
    entry_high: float
    stop_loss: float
    target_1: float
    target_2: float
    risk_per_share: float
    rr_ratio: float
    shares: int
    position_value_egp: float
    risk_egp: float
    risk_pct_of_account: float
    indicators: Dict
    rationale: List[str]
    valid: bool


def find_setup(df: pd.DataFrame, ticker: str, account_size_egp: float = None) -> Optional[SetupResult]:
    """
    Find a single setup for one ticker.
    Returns SetupResult or None if no valid setup.
    """
    if account_size_egp is None:
        account_size_egp = SETUP_CONFIG["default_account_egp"]
    
    if len(df) < SETUP_CONFIG["min_bars"]:
        return None
    
    latest = df.iloc[-1]
    
    # --- Rule 1: Trend Check ---
    trend_bull = bool(latest["trend_bull"]) if not pd.isna(latest.get("trend_bull")) else False
    if not trend_bull:
        return None
    
    # --- Rule 2: RSI Check ---
    rsi = float(latest["rsi_14"]) if not pd.isna(latest.get("rsi_14")) else 50.0
    if rsi < SETUP_CONFIG["rsi_min"] or rsi > SETUP_CONFIG["rsi_max"]:
        return None
    
    # --- Rule 3: Volume Check ---
    vol_ratio = float(latest["volume_ratio"]) if not pd.isna(latest.get("volume_ratio")) else 0.0
    if vol_ratio < SETUP_CONFIG["min_volume_ratio"]:
        return None
    
    # --- Rule 4: Volatility Check ---
    atr = float(latest["atr_14"]) if not pd.isna(latest.get("atr_14")) else 0.0
    current_price = float(latest["close"])
    atr_pct = (atr / current_price * 100) if current_price > 0 else 0.0
    if atr_pct < SETUP_CONFIG["min_atr_pct"] or atr_pct > SETUP_CONFIG["max_atr_pct"]:
        return None
    
    # --- Rule 5: Entry Zone (pullback to EMA20) ---
    ema20 = float(latest["ema_20"]) if not pd.isna(latest.get("ema_20")) else current_price
    entry_distance_pct = abs(current_price - ema20) / current_price * 100
    if entry_distance_pct > SETUP_CONFIG["max_entry_distance_pct"]:
        return None
    
    entry = ema20
    entry_low = entry * 0.995
    entry_high = entry * 1.005
    
    # --- Rule 6: Stop Loss ---
    # 1.5x ATR below entry, or below support_20, whichever is lower
    stop_atr = entry - SETUP_CONFIG["atr_stop_multiplier"] * atr
    support = float(latest["support_20"]) if not pd.isna(latest.get("support_20")) else stop_atr
    stop = min(stop_atr, support * 0.99)
    
    risk_per_share = entry - stop
    if risk_per_share <= 0:
        return None
    
    # --- Rule 7: Target & R/R ---
    target = entry + SETUP_CONFIG["target_rr"] * risk_per_share
    rr = (target - entry) / risk_per_share
    if rr < SETUP_CONFIG["min_rr"]:
        return None
    
    # Check target is realistic (not beyond 20-day resistance by >5%)
    resistance = float(latest["resistance_20"]) if not pd.isna(latest.get("resistance_20")) else target * 1.1
    if target > resistance * 1.05:
        return None
    
    # --- Position Sizing ---
    risk_amount = account_size_egp * (SETUP_CONFIG["risk_per_trade_pct"] / 100)
    max_position = account_size_egp * (SETUP_CONFIG["max_position_pct"] / 100)
    
    shares_by_risk = int(risk_amount / risk_per_share)
    shares_by_position = int(max_position / entry)
    shares = min(shares_by_risk, shares_by_position)
    
    # Round to lot size
    lot = SETUP_CONFIG["lot_size"]
    shares = (shares // lot) * lot
    if shares < lot:
        return None  # Can't even buy one lot
    
    actual_risk = shares * risk_per_share
    actual_position = shares * entry
    
    # Extended target (3.5x risk for partial exit)
    target_2 = entry + 3.5 * risk_per_share
    
    rationale = [
        f"Price near EMA20 ({round(ema20, 2)}) in uptrend (EMA50 > SMA200)",
        f"RSI {round(rsi, 1)} in neutral zone ({SETUP_CONFIG['rsi_min']}-{SETUP_CONFIG['rsi_max']})",
        f"Volume {round(vol_ratio, 2)}x average",
        f"ATR {round(atr_pct, 2)}% — within acceptable range",
        f"Stop at {round(stop, 2)} (1.5x ATR / support)",
        f"Target at {round(target, 2)} ({round(rr, 1)}:1 R/R)",
        f"Position: {shares} shares = EGP {round(actual_position, 0):,} ({round(actual_risk / account_size_egp * 100, 2)}% risk)",
    ]
    
    return SetupResult(
        ticker=ticker,
        date=str(latest["date"]),
        setup_type="trend_pullback_ema20",
        current_price=round(current_price, 4),
        entry_low=round(entry_low, 4),
        entry_high=round(entry_high, 4),
        stop_loss=round(stop, 4),
        target_1=round(target, 4),
        target_2=round(target_2, 4),
        risk_per_share=round(risk_per_share, 4),
        rr_ratio=round(rr, 2),
        shares=shares,
        position_value_egp=round(actual_position, 2),
        risk_egp=round(actual_risk, 2),
        risk_pct_of_account=round(actual_risk / account_size_egp * 100, 2),
        indicators={
            "rsi": round(rsi, 1),
            "trend": "bullish" if trend_bull else "bearish",
            "volume_ratio": round(vol_ratio, 2),
            "atr_pct": round(atr_pct, 2),
            "ema_20": round(ema20, 4),
            "sma_200": round(float(latest["sma_200"]), 4) if not pd.isna(latest.get("sma_200")) else None,
        },
        rationale=rationale,
        valid=True,
    )


def scan_universe(tickers: List[str], account_size_egp: float = None) -> List[SetupResult]:
    """Scan a list of tickers and return all valid setups."""
    from data_fetcher import fetch_ticker
    from technical_engine import compute_indicators
    
    if account_size_egp is None:
        account_size_egp = SETUP_CONFIG["default_account_egp"]
    
    setups = []
    for ticker in tickers:
        try:
            df = fetch_ticker(ticker, period="2y")
            if df is None or len(df) < SETUP_CONFIG["min_bars"]:
                continue
            df = compute_indicators(df)
            setup = find_setup(df, ticker, account_size_egp)
            if setup and setup.valid:
                setups.append(setup)
        except Exception as e:
            print(f"[SetupFinder] Error scanning {ticker}: {e}")
            continue
    
    # Sort by R/R descending, then volume ratio
    setups.sort(key=lambda s: (s.rr_ratio, s.indicators.get("volume_ratio", 0)), reverse=True)
    return setups


if __name__ == "__main__":
    from datetime import datetime
    # Test with synthetic data
    dates = pd.date_range(end=datetime.now(), periods=250, freq="B")
    np.random.seed(42)
    trend = np.linspace(100, 130, 250)
    noise = np.random.randn(250).cumsum() * 0.5
    prices = trend + noise
    
    test_df = pd.DataFrame({
        "date": dates,
        "open": prices + np.random.randn(250) * 0.3,
        "high": prices + abs(np.random.randn(250)) * 0.5 + 0.3,
        "low": prices - abs(np.random.randn(250)) * 0.5 - 0.3,
        "close": prices + np.random.randn(250) * 0.2,
        "volume": np.random.randint(100000, 500000, 250)
    })
    
    from technical_engine import compute_indicators
    test_df = compute_indicators(test_df)
    setup = find_setup(test_df, "TEST.EGX", account_size_egp=100_000)
    if setup:
        print(f"✅ Setup found for {setup.ticker}:")
        print(f"   Entry: {setup.entry_low} - {setup.entry_high}")
        print(f"   Stop: {setup.stop_loss}")
        print(f"   Target: {setup.target_1}")
        print(f"   R/R: {setup.rr_ratio}")
        print(f"   Shares: {setup.shares} (EGP {setup.position_value_egp:,})")
        for r in setup.rationale:
            print(f"   → {r}")
    else:
        print("❌ No setup found")
