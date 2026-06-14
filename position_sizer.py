"""
Sentinel-EGX v5.0 — Position Sizer
===================================
Risk-based position sizing. No guessing. No emotion.
"""

from typing import Dict, Optional
from dataclasses import dataclass


@dataclass
class PositionSizeResult:
    shares: int
    position_value_egp: float
    risk_egp: float
    risk_pct: float
    position_pct: float
    lots: int
    error: Optional[str] = None


def calculate_position_size(
    account_size_egp: float,
    entry_price: float,
    stop_price: float,
    risk_per_trade_pct: float = 1.0,
    max_position_pct: float = 10.0,
    lot_size: int = 100
) -> PositionSizeResult:
    """
    Calculate position size based on risk management rules.
    
    Rules:
    1. Risk exactly risk_per_trade_pct of account
    2. But don't exceed max_position_pct of account in one position
    3. Round down to lot size
    """
    if account_size_egp <= 0:
        return PositionSizeResult(0, 0, 0, 0, 0, 0, "Account size must be positive")
    
    if entry_price <= 0:
        return PositionSizeResult(0, 0, 0, 0, 0, 0, "Entry price must be positive")
    
    risk_per_share = entry_price - stop_price
    if risk_per_share <= 0:
        return PositionSizeResult(0, 0, 0, 0, 0, 0, "Stop must be below entry price")
    
    max_risk_egp = account_size_egp * (risk_per_trade_pct / 100)
    max_position_egp = account_size_egp * (max_position_pct / 100)
    
    # Shares based on risk
    shares_by_risk = int(max_risk_egp / risk_per_share)
    
    # Shares based on max position size
    shares_by_position = int(max_position_egp / entry_price)
    
    shares = min(shares_by_risk, shares_by_position)
    shares = (shares // lot_size) * lot_size
    
    if shares < lot_size:
        return PositionSizeResult(0, 0, 0, 0, 0, 0, f"Cannot afford minimum lot ({lot_size} shares). Reduce risk % or increase account.")
    
    actual_risk = shares * risk_per_share
    actual_position = shares * entry_price
    
    return PositionSizeResult(
        shares=shares,
        position_value_egp=round(actual_position, 2),
        risk_egp=round(actual_risk, 2),
        risk_pct=round(actual_risk / account_size_egp * 100, 2),
        position_pct=round(actual_position / account_size_egp * 100, 2),
        lots=shares // lot_size,
    )


def format_position_size(result: PositionSizeResult) -> str:
    """Human-readable position size summary."""
    if result.error:
        return f"❌ {result.error}"
    
    return f"""📊 Position Size
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Shares:     {result.shares:,} ({result.lots} lots)
Entry:      EGP {result.position_value_egp:,.2f}
Risk:       EGP {result.risk_egp:,.2f} ({result.risk_pct}% of account)
Allocation: {result.position_pct}% of account
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"""


if __name__ == "__main__":
    # Test
    result = calculate_position_size(
        account_size_egp=100_000,
        entry_price=72.20,
        stop_price=69.50,
        risk_per_trade_pct=1.0,
        max_position_pct=10.0,
        lot_size=100
    )
    print(format_position_size(result))
