"""
Sentinel-EGX v5.0 — Enhanced Technical Engine
===============================================
Additional indicators for richer analysis (Bollinger, VWAP, Stochastic, ADX).
Compatible with existing technical_engine.py — import from here or merge.
"""

import numpy as np
import pandas as pd
from typing import Dict


def compute_indicators_enhanced(df: pd.DataFrame) -> pd.DataFrame:
    """
    Compute all technical indicators including TradingView-style additions.
    Returns DataFrame with original columns + all indicators.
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

    # --- Stochastic Oscillator (14, 3) ---
    lowest_14 = low.rolling(window=14).min()
    highest_14 = high.rolling(window=14).max()
    k_raw = 100 * (close - lowest_14) / (highest_14 - lowest_14).replace(0, np.nan)
    df["stoch_k"] = k_raw.rolling(window=3).mean()
    df["stoch_d"] = df["stoch_k"].rolling(window=3).mean()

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

    # --- Bollinger Bands (20, 2) ---
    df["bb_sma_20"] = close.rolling(window=20).mean()
    bb_std = close.rolling(window=20).std()
    df["bb_upper"] = df["bb_sma_20"] + 2 * bb_std
    df["bb_lower"] = df["bb_sma_20"] - 2 * bb_std
    df["bb_width"] = (df["bb_upper"] - df["bb_lower"]) / df["bb_sma_20"]
    df["bb_pct"] = (close - df["bb_lower"]) / (df["bb_upper"] - df["bb_lower"]).replace(0, np.nan)

    # --- Volume ---
    df["volume_sma_20"] = volume.rolling(window=20).mean()
    df["volume_ratio"] = volume / df["volume_sma_20"].replace(0, np.nan)

    # --- VWAP (intraday-style approximation using daily bars) ---
    typical_price = (high + low + close) / 3
    vwap_cumvol = volume.cumsum()
    vwap_cumtp = (typical_price * volume).cumsum()
    df["vwap"] = vwap_cumtp / vwap_cumvol.replace(0, np.nan)

    # --- ADX (14) ---
    plus_dm = high.diff()
    minus_dm = -low.diff()
    plus_dm = plus_dm.where((plus_dm > minus_dm) & (plus_dm > 0), 0.0)
    minus_dm = minus_dm.where((minus_dm > plus_dm) & (minus_dm > 0), 0.0)

    atr_14 = tr.rolling(window=14).mean()
    plus_di = 100 * plus_dm.rolling(window=14).mean() / atr_14.replace(0, np.nan)
    minus_di = 100 * minus_dm.rolling(window=14).mean() / atr_14.replace(0, np.nan)
    dx = 100 * (plus_di - minus_di).abs() / (plus_di + minus_di).replace(0, np.nan)
    df["adx_14"] = dx.rolling(window=14).mean()
    df["plus_di"] = plus_di
    df["minus_di"] = minus_di

    # --- Support / Resistance (20-day) ---
    df["resistance_20"] = high.rolling(window=20).max()
    df["support_20"] = low.rolling(window=20).min()

    # --- Trend direction ---
    df["trend_bull"] = df["ema_50"] > df["sma_200"]

    return df


def get_latest_snapshot_enhanced(df: pd.DataFrame) -> Dict:
    """Return the latest bar's indicator values including new ones."""
    if df.empty:
        return {}
    latest = df.iloc[-1]
    snap = {
        "date": latest["date"],
        "close": round(float(latest["close"]), 4),
        "ema_20": _round_or_none(latest, "ema_20"),
        "ema_50": _round_or_none(latest, "ema_50"),
        "sma_200": _round_or_none(latest, "sma_200"),
        "rsi_14": _round_or_none(latest, "rsi_14"),
        "stoch_k": _round_or_none(latest, "stoch_k"),
        "stoch_d": _round_or_none(latest, "stoch_d"),
        "macd_hist": _round_or_none(latest, "macd_hist"),
        "atr_14": _round_or_none(latest, "atr_14"),
        "bb_upper": _round_or_none(latest, "bb_upper"),
        "bb_lower": _round_or_none(latest, "bb_lower"),
        "bb_pct": _round_or_none(latest, "bb_pct"),
        "vwap": _round_or_none(latest, "vwap"),
        "adx_14": _round_or_none(latest, "adx_14"),
        "plus_di": _round_or_none(latest, "plus_di"),
        "minus_di": _round_or_none(latest, "minus_di"),
        "volume_ratio": _round_or_none(latest, "volume_ratio"),
        "resistance_20": _round_or_none(latest, "resistance_20"),
        "support_20": _round_or_none(latest, "support_20"),
        "trend_bull": bool(latest["trend_bull"]) if not pd.isna(latest.get("trend_bull")) else False,
    }
    return snap


def _round_or_none(row, col, decimals=2):
    if col not in row or pd.isna(row[col]):
        return None
    return round(float(row[col]), decimals)


if __name__ == "__main__":
    from datetime import datetime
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
        "volume": np.random.randint(100000, 500000, 250),
    })
    test_df = compute_indicators_enhanced(test_df)
    snap = get_latest_snapshot_enhanced(test_df)
    print("Latest snapshot (enhanced indicators):")
    for k, v in snap.items():
        print(f"  {k}: {v}")
