"""
Sentinel-EGX v5.0 — Backtest Engine
====================================
Walk-forward backtest for the trend-pullback setup strategy.
Honest metrics. No curve-fitting. No hindsight bias.

Rules:
- Setup triggers at close of day N (based on indicators up to day N)
- Entry at open of day N+1 (realistic execution)
- Exit at target, stop, or 10-day time stop
- 0.125% commission per side (EGX typical)
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Optional
from dataclasses import dataclass

from technical_engine import compute_indicators
from setup_finder import find_setup, SETUP_CONFIG


@dataclass
class BacktestTrade:
    entry_date: str
    entry_price: float
    exit_date: str
    exit_price: float
    exit_reason: str
    pnl_pct: float
    pnl_after_costs: float
    rr_planned: float
    holding_days: int


@dataclass
class BacktestResult:
    ticker: str
    total_trades: int
    win_rate: float
    avg_pnl_pct: float
    avg_win_pct: float
    avg_loss_pct: float
    profit_factor: float
    expectancy_pct: float
    max_drawdown_pct: float
    sharpe_ratio: float
    total_return_pct: float
    benchmark_return_pct: float
    alpha_pct: float
    trades: List[BacktestTrade]


def backtest_ticker(df: pd.DataFrame, ticker: str,
                    commission_pct: float = 0.125,
                    time_stop_days: int = 10) -> Optional[BacktestResult]:
    """
    Walk-forward backtest for a single ticker.
    
    Strategy:
    - At each bar, check if setup is valid
    - If valid, enter at NEXT open
    - Exit at target, stop, or time stop
    """
    if len(df) < SETUP_CONFIG["min_bars"] + time_stop_days + 5:
        return None
    
    df = df.copy().sort_values("date").reset_index(drop=True)
    
    trades = []
    i = SETUP_CONFIG["min_bars"]
    
    while i < len(df) - time_stop_days - 1:
        # Look at data up to bar i
        window = df.iloc[:i+1].copy()
        window = compute_indicators(window)
        
        setup = find_setup(window, ticker, account_size_egp=100_000)
        
        if setup and setup.valid:
            # Enter at next open
            entry_idx = i + 1
            if entry_idx >= len(df):
                break
            
            entry_price = float(df.iloc[entry_idx]["open"])
            entry_date = str(df.iloc[entry_idx]["date"])
            
            stop_price = setup.stop_loss
            target_price = setup.target_1
            
            # Simulate forward
            exit_idx = None
            exit_price = None
            exit_reason = None
            
            for j in range(entry_idx, min(entry_idx + time_stop_days, len(df))):
                row = df.iloc[j]
                low = float(row["low"])
                high = float(row["high"])
                
                # Check stop first (worst case assumption)
                if low <= stop_price:
                    exit_idx = j
                    exit_price = stop_price
                    exit_reason = "stop"
                    break
                
                # Check target
                if high >= target_price:
                    exit_idx = j
                    exit_price = target_price
                    exit_reason = "target"
                    break
            
            # Time stop
            if exit_idx is None:
                exit_idx = min(entry_idx + time_stop_days - 1, len(df) - 1)
                exit_price = float(df.iloc[exit_idx]["close"])
                exit_reason = "time"
            
            exit_date = str(df.iloc[exit_idx]["date"])
            holding_days = exit_idx - entry_idx + 1
            
            # P&L before costs
            pnl_pct = (exit_price / entry_price - 1) * 100
            
            # Costs: commission in + commission out
            costs_pct = 2 * commission_pct
            pnl_after_costs = pnl_pct - costs_pct
            
            trades.append(BacktestTrade(
                entry_date=entry_date,
                entry_price=round(entry_price, 4),
                exit_date=exit_date,
                exit_price=round(exit_price, 4),
                exit_reason=exit_reason,
                pnl_pct=round(pnl_pct, 2),
                pnl_after_costs=round(pnl_after_costs, 2),
                rr_planned=setup.rr_ratio,
                holding_days=holding_days,
            ))
            
            # Skip ahead to avoid overlapping trades
            i = exit_idx + 1
        else:
            i += 1
    
    if not trades:
        return None
    
    # Calculate metrics
    pnls = [t.pnl_after_costs for t in trades]
    wins = [p for p in pnls if p > 0]
    losses = [p for p in pnls if p < 0]
    
    total_trades = len(trades)
    win_rate = len(wins) / total_trades * 100 if total_trades > 0 else 0
    avg_pnl = np.mean(pnls) if pnls else 0
    avg_win = np.mean(wins) if wins else 0
    avg_loss = np.mean(losses) if losses else 0
    
    # Profit factor
    gross_profit = sum(wins)
    gross_loss = abs(sum(losses))
    profit_factor = gross_profit / gross_loss if gross_loss > 0 else float('inf')
    
    # Expectancy
    win_pct = len(wins) / total_trades if total_trades > 0 else 0
    loss_pct = len(losses) / total_trades if total_trades > 0 else 0
    expectancy = win_pct * avg_win - loss_pct * abs(avg_loss)
    
    # Cumulative returns & max drawdown
    cumulative = 1.0
    peak = 1.0
    max_dd = 0.0
    for p in pnls:
        cumulative *= (1 + p / 100)
        if cumulative > peak:
            peak = cumulative
        dd = (peak - cumulative) / peak
        if dd > max_dd:
            max_dd = dd
    
    total_return = (cumulative - 1) * 100
    
    # Sharpe (simplified, assuming 0% risk-free rate)
    returns = np.array(pnls) / 100
    sharpe = (returns.mean() / returns.std()) * np.sqrt(252 / np.mean([t.holding_days for t in trades])) if returns.std() > 0 else 0
    
    # Benchmark: buy and hold
    bench_start = float(df.iloc[SETUP_CONFIG["min_bars"]]["close"])
    bench_end = float(df.iloc[-1]["close"])
    benchmark_return = (bench_end / bench_start - 1) * 100
    
    alpha = total_return - benchmark_return
    
    return BacktestResult(
        ticker=ticker,
        total_trades=total_trades,
        win_rate=round(win_rate, 1),
        avg_pnl_pct=round(avg_pnl, 2),
        avg_win_pct=round(avg_win, 2),
        avg_loss_pct=round(avg_loss, 2),
        profit_factor=round(profit_factor, 2),
        expectancy_pct=round(expectancy, 2),
        max_drawdown_pct=round(max_dd * 100, 2),
        sharpe_ratio=round(sharpe, 2),
        total_return_pct=round(total_return, 2),
        benchmark_return_pct=round(benchmark_return, 2),
        alpha_pct=round(alpha, 2),
        trades=trades,
    )


def format_backtest_result(result: BacktestResult) -> str:
    """Human-readable backtest summary."""
    return f"""
📊 BACKTEST RESULT: {result.ticker}
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Total Trades:     {result.total_trades}
Win Rate:         {result.win_rate:.1f}%
Avg P&L/Trade:    {result.avg_pnl_pct:+.2f}%
Avg Win:          +{result.avg_win_pct:.2f}%
Avg Loss:         {result.avg_loss_pct:.2f}%
Profit Factor:    {result.profit_factor:.2f}
Expectancy:       {result.expectancy_pct:+.2f}% per trade
Max Drawdown:     {result.max_drawdown_pct:.2f}%
Sharpe Ratio:     {result.sharpe_ratio:.2f}
Total Return:     {result.total_return_pct:+.2f}%
Buy & Hold:       {result.benchmark_return_pct:+.2f}%
Alpha vs B&H:     {result.alpha_pct:+.2f}%
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""


if __name__ == "__main__":
    # Test with synthetic data
    import pandas as pd
    import numpy as np
    from datetime import datetime
    
    dates = pd.date_range(end=datetime.now(), periods=500, freq="B")
    np.random.seed(42)
    trend = np.linspace(100, 150, 500)
    noise = np.random.randn(500).cumsum() * 0.5
    prices = trend + noise
    
    test_df = pd.DataFrame({
        "date": dates,
        "open": prices + np.random.randn(500) * 0.3,
        "high": prices + abs(np.random.randn(500)) * 0.5 + 0.3,
        "low": prices - abs(np.random.randn(500)) * 0.5 - 0.3,
        "close": prices + np.random.randn(500) * 0.2,
        "volume": np.random.randint(100000, 500000, 500)
    })
    
    result = backtest_ticker(test_df, "TEST.EGX")
    if result:
        print(format_backtest_result(result))
        print(f"\nLast 5 trades:")
        for t in result.trades[-5:]:
            print(f"  {t.entry_date} → {t.exit_date}: {t.pnl_after_costs:+.2f}% ({t.exit_reason}, {t.holding_days}d)")
    else:
        print("No trades generated in backtest")
