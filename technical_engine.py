"""
Sentinel-EGX v5.0 — Technical Engine
=======================================
Clean, minimal indicators. No fantasy. No over-engineering.
Only what matters for trend-following pullback setups.
"""

import numpy as np
import pandas as pd
from typing import Dict, Tuple


def compute_indicators(df: pd.DataFrame) -> pd.DataFrame:
    """
    Compute essential technical indicators.
    Returns DataFrame with original columns + indicators.
    """
    df = df.copy().sort_values("date").reset_index(drop=True)
    close = df["close"]
    high = df["high"]
    low = df["low"]
    volume = df["volume"]
    
    # --- Trend ---
    df["ema_20"] = close.ewm(span=20, adjust=False).mean()
    df["ema_50"] = close.ewm(span=50, adjust=False).mean()
    df["sma_200"] = close.rolling(window=200).mean()
    
    # --- Momentum: RSI (Wilder, 14) ---
    delta = close.diff()
    gain = delta.where(delta > 0, 0.0)
    loss = (-delta).where(delta < 0, 0.0)
    avg_gain = gain.ewm(alpha=1/14, min_periods=14).mean()
    avg_loss = loss.ewm(alpha=1/14, min_periods=14).mean()
    rs = avg_gain / avg_loss.replace(0, np.nan)
    df["rsi_14"] = 100 - (100 / (1 + rs))
    
    # --- MACD ---
    ema12 = close.ewm(span=12, adjust=False).mean()
    ema26 = close.ewm(span=26, adjust=False).mean()
    df["macd_line"] = ema12 - ema26
    df["macd_signal"] = df["macd_line"].ewm(span=9, adjust=False).mean()
    df["macd_hist"] = df["macd_line"] - df["macd_signal"]
    
    # --- Volatility: ATR (14) ---
    tr1 = high - low
    tr2 = (high - close.shift()).abs()
    tr3 = (low - close.shift()).abs()
    tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
    df["atr_14"] = tr.rolling(window=14).mean()
    
    # --- Volume ---
    df["volume_sma_20"] = volume.rolling(window=20).mean()
    df["volume_ratio"] = volume / df["volume_sma_20"].replace(0, np.nan)
    
    # --- Support / Resistance (20-day) ---
    df["resistance_20"] = high.rolling(window=20).max()
    df["support_20"] = low.rolling(window=20).min()
    
    # --- Trend direction ---
    df["trend_bull"] = df["ema_50"] > df["sma_200"]
    
    return df


def get_latest_snapshot(df: pd.DataFrame) -> Dict:
    """Return the latest bar's indicator values as a dict."""
    if df.empty:
        return {}
    latest = df.iloc[-1]
    return {
        "date": latest["date"],
        "close": round(float(latest["close"]), 4),
        "ema_20": round(float(latest["ema_20"]), 4) if not pd.isna(latest["ema_20"]) else None,
        "ema_50": round(float(latest["ema_50"]), 4) if not pd.isna(latest["ema_50"]) else None,
        "sma_200": round(float(latest["sma_200"]), 4) if not pd.isna(latest["sma_200"]) else None,
        "rsi_14": round(float(latest["rsi_14"]), 2) if not pd.isna(latest["rsi_14"]) else None,
        "macd_hist": round(float(latest["macd_hist"]), 4) if not pd.isna(latest["macd_hist"]) else None,
        "atr_14": round(float(latest["atr_14"]), 4) if not pd.isna(latest["atr_14"]) else None,
        "volume_ratio": round(float(latest["volume_ratio"]), 2) if not pd.isna(latest["volume_ratio"]) else None,
        "resistance_20": round(float(latest["resistance_20"]), 4) if not pd.isna(latest["resistance_20"]) else None,
        "support_20": round(float(latest["support_20"]), 4) if not pd.isna(latest["support_20"]) else None,
        "trend_bull": bool(latest["trend_bull"]) if not pd.isna(latest["trend_bull"]) else False,
    }


if __name__ == "__main__":
    # Test with synthetic data for module testing
    dates = pd.date_range(end=datetime.now(), periods=250, freq="B")
    np.random.seed(42)
    noise = np.random.randn(250).cumsum() * 0.5
    prices = 100 + noise
    
    test_df = pd.DataFrame({
        "date": dates,
        "open": prices + np.random.randn(250) * 0.3,
        "high": prices + abs(np.random.randn(250)) * 0.5 + 0.3,
        "low": prices - abs(np.random.randn(250)) * 0.5 - 0.3,
        "close": prices + np.random.randn(250) * 0.2,
        "volume": np.random.randint(100000, 500000, 250)
    })
    
    test_df = compute_indicators(test_df)
    snap = get_latest_snapshot(test_df)
    print("Latest snapshot:")
    for k, v in snap.items():
        print(f"  {k}: {v}")
