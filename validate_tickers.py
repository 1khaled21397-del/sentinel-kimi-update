# Sentinel-EGX Ticker Validation
# Run this to find which EGX tickers Yahoo Finance actually has data for.
# Usage: python validate_tickers.py

import yfinance as yf
from concurrent.futures import ThreadPoolExecutor, as_completed

EGX_TICKERS = [
    "COMI.EGX", "HRHO.EGX", "TMGH.EGX", "ETEL.EGX", "PHDC.EGX",
    "VLMR.EGX", "GBCO.EGX", "MNHD.EGX", "ORWE.EGX", "RAYA.EGX",
    "ABUK.EGX", "MCQE.EGX", "AMOC.EGX", "EAST.EGX", "EGCH.EGX",
    "BTFH.EGX", "EGAL.EGX", "JUFO.EGX", "ORHD.EGX", "OIH.EGX",
    "ADIB.EGX", "ARCC.EGX", "ORAS.EGX", "EMFD.EGX", "EFID.EGX",
    "ISPH.EGX", "FWRY.EGX", "RMDA.EGX", "EFIH.EGX", "CCAP.EGX",
    "DSCW.EGX", "MEPA.EGX", "ATQA.EGX", "UNIT.EGX", "ZMID.EGX",
    "MPCO.EGX", "AJWA.EGX", "ASPI.EGX", "COSG.EGX", "CNFN.EGX",
    "EGTS.EGX", "MPRC.EGX", "ETRS.EGX", "EHDR.EGX", "KABO.EGX",
    "ELSH.EGX", "SVCE.EGX", "AMER.EGX", "GTHE.EGX", "SUGR.EGX",
]

YF_SUFFIX = ".CA"


def _check_ticker(ticker_egx: str) -> dict:
    """Try to fetch 5 days of data for a ticker."""
    yf_ticker = ticker_egx.replace(".EGX", YF_SUFFIX)
    try:
        df = yf.download(yf_ticker, period="5d", progress=False, auto_adjust=True)
        if df.empty:
            return {"ticker": ticker_egx, "yf": yf_ticker, "ok": False, "bars": 0}
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
        return {
            "ticker": ticker_egx,
            "yf": yf_ticker,
            "ok": True,
            "bars": len(df),
            "last_close": float(df["Close"].iloc[-1]) if "Close" in df.columns else None,
        }
    except Exception as e:
        return {"ticker": ticker_egx, "yf": yf_ticker, "ok": False, "bars": 0, "error": str(e)}


if __name__ == "__main__":
    import pandas as pd
    print(f"Checking {len(EGX_TICKERS)} tickers on Yahoo Finance...")
    print("=" * 50)

    results = []
    with ThreadPoolExecutor(max_workers=5) as executor:
        futures = {executor.submit(_check_ticker, t): t for t in EGX_TICKERS}
        for future in as_completed(futures):
            results.append(future.result())

    results.sort(key=lambda r: r["ticker"])

    ok = [r for r in results if r["ok"]]
    bad = [r for r in results if not r["ok"]]

    print(f"\n✅ Available: {len(ok)} tickers")
    for r in ok:
        close = f" @ {r['last_close']:.2f}" if r.get("last_close") else ""
        print(f"   {r['ticker']}{close}")

    print(f"\n❌ Not available: {len(bad)} tickers")
    for r in bad:
        print(f"   {r['ticker']} (tried {r['yf']})")

    # Generate a clean list for config.yaml
    print("\n" + "=" * 50)
    print("# Update config.yaml with these valid tickers:")
    print("tickers:")
    for r in ok:
        print(f"  - {r['ticker']}")
