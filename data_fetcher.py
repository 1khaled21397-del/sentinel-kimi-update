"""
Sentinel-EGX v5.0 — Data Fetcher
=================================
Real EGX data via yfinance (free). No synthetic. No EODHD required.
EGX tickers use .CA suffix on Yahoo Finance.
Simple SQLite cache — stores last fetched date per ticker.
"""

import yfinance as yf
import pandas as pd
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional, List, Dict

SCRIPT_DIR = Path(__file__).parent.resolve()
CACHE_DB = SCRIPT_DIR / "sentinel_v5_cache.db"

# EGX ticker suffix mapping
YF_SUFFIX = ".CA"

# EGX trading calendar: Sunday(6) through Thursday(3)
EGX_WEEKEND = {4, 5}  # Friday, Saturday


def _init_cache():
    conn = sqlite3.connect(CACHE_DB)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS cache_meta (
            ticker TEXT PRIMARY KEY,
            last_date TEXT,
            fetched_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS cache_data (
            ticker TEXT,
            date TEXT,
            open REAL,
            high REAL,
            low REAL,
            close REAL,
            volume INTEGER,
            PRIMARY KEY (ticker, date)
        )
    """)
    conn.commit()
    conn.close()


_init_cache()


def is_egx_trading_day(dt: datetime) -> bool:
    return dt.weekday() not in EGX_WEEKEND


def _to_yf_ticker(ticker_egx: str) -> str:
    """Convert COMI.EGX → COMI.CA for Yahoo Finance."""
    return ticker_egx.replace(".EGX", YF_SUFFIX)


def _from_yf_ticker(ticker_yf: str) -> str:
    return ticker_yf.replace(YF_SUFFIX, ".EGX")


def fetch_ticker(ticker_egx: str, period: str = "2y", force_refresh: bool = False) -> Optional[pd.DataFrame]:
    """
    Fetch EOD data for an EGX ticker from Yahoo Finance.
    Returns clean OHLCV DataFrame or None if unavailable.
    """
    yf_ticker = _to_yf_ticker(ticker_egx)
    
    # Check cache first
    if not force_refresh:
        cached = _load_from_cache(ticker_egx)
        if cached is not None and len(cached) >= 50:
            # Check if cache is recent (within 2 trading days)
            last_date = pd.to_datetime(cached["date"].iloc[-1])
            today = datetime.now()
            days_since = sum(1 for i in range(1, 8) if is_egx_trading_day(today - timedelta(days=i)) and (today - timedelta(days=i)) > last_date)
            if days_since <= 2:
                return cached
    
    try:
        df = yf.download(yf_ticker, period=period, progress=False, auto_adjust=True)
    except Exception as e:
        print(f"[DataFetcher] yfinance error for {ticker_egx}: {e}")
        return None
    
    if df.empty or len(df) < 30:
        return None
    
    # yfinance returns MultiIndex columns in newer versions
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    
    df = df.reset_index()
    
    # Standardize column names
    col_map = {
        "Date": "date",
        "Open": "open",
        "High": "high",
        "Low": "low",
        "Close": "close",
        "Volume": "volume",
    }
    df = df.rename(columns={c: col_map.get(c, c) for c in df.columns})
    
    # Ensure required columns exist
    required = ["date", "open", "high", "low", "close", "volume"]
    for col in required:
        if col not in df.columns:
            return None
    
    df["date"] = pd.to_datetime(df["date"])
    for col in ["open", "high", "low", "close", "volume"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    
    df = df.dropna(subset=["close"])
    df.attrs["ticker"] = ticker_egx
    df.attrs["source"] = "yfinance"
    
    _save_to_cache(ticker_egx, df)
    return df


def _load_from_cache(ticker_egx: str) -> Optional[pd.DataFrame]:
    conn = sqlite3.connect(CACHE_DB)
    try:
        df = pd.read_sql_query(
            "SELECT date, open, high, low, close, volume FROM cache_data WHERE ticker = ? ORDER BY date",
            conn, params=(ticker_egx,)
        )
        if df.empty:
            return None
        df["date"] = pd.to_datetime(df["date"])
        df.attrs["ticker"] = ticker_egx
        df.attrs["source"] = "cache"
        return df
    except Exception:
        return None
    finally:
        conn.close()


def _save_to_cache(ticker_egx: str, df: pd.DataFrame):
    conn = sqlite3.connect(CACHE_DB)
    try:
        # Delete old data for this ticker
        conn.execute("DELETE FROM cache_data WHERE ticker = ?", (ticker_egx,))
        
        # Insert new data
        for _, row in df.iterrows():
            conn.execute(
                "INSERT OR REPLACE INTO cache_data (ticker, date, open, high, low, close, volume) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (ticker_egx, row["date"].strftime("%Y-%m-%d"), 
                 float(row["open"]), float(row["high"]), float(row["low"]), 
                 float(row["close"]), int(row["volume"]))
            )
        
        last_date = df["date"].iloc[-1].strftime("%Y-%m-%d")
        conn.execute(
            "INSERT OR REPLACE INTO cache_meta (ticker, last_date) VALUES (?, ?)",
            (ticker_egx, last_date)
        )
        conn.commit()
    finally:
        conn.close()


def get_cache_stats() -> Dict:
    conn = sqlite3.connect(CACHE_DB)
    try:
        cursor = conn.execute("SELECT COUNT(DISTINCT ticker), MAX(fetched_at) FROM cache_meta")
        row = cursor.fetchone()
        return {
            "cached_tickers": row[0] or 0,
            "last_fetch": row[1],
        }
    finally:
        conn.close()


def clear_cache():
    conn = sqlite3.connect(CACHE_DB)
    try:
        conn.execute("DELETE FROM cache_data")
        conn.execute("DELETE FROM cache_meta")
        conn.commit()
    finally:
        conn.close()


if __name__ == "__main__":
    # Test with a known EGX ticker
    test_tickers = ["COMI.EGX", "HRHO.EGX", "TMGH.EGX"]
    for t in test_tickers:
        df = fetch_ticker(t, period="6mo")
        if df is not None:
            print(f"✅ {t}: {len(df)} bars, last={df['date'].iloc[-1].date()}, close={df['close'].iloc[-1]:.2f}")
        else:
            print(f"❌ {t}: No data available")
