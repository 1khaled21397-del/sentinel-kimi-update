"""
Sentinel-EGX v5.0 — Trade Journal
==================================
SQLite-based trade tracking. The most important feature.
Know your real numbers. No self-deception.
"""

import sqlite3
import json
from datetime import datetime
from typing import Dict, List, Optional
from dataclasses import dataclass
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent.resolve()
JOURNAL_DB = SCRIPT_DIR / "trade_journal.db"


@dataclass
class Trade:
    id: int
    ticker: str
    entry_date: str
    entry_price: float
    shares: int
    stop_price: float
    target_price: float
    exit_date: Optional[str]
    exit_price: Optional[float]
    exit_reason: Optional[str]
    pnl_egp: Optional[float]
    pnl_pct: Optional[float]
    rr_planned: float
    setup_type: str
    notes: str
    status: str


class TradeJournal:
    def __init__(self, db_path: str = None):
        self.db_path = db_path or str(JOURNAL_DB)
        self._init_tables()
    
    def _init_tables(self):
        conn = sqlite3.connect(self.db_path)
        try:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS trades (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    ticker TEXT NOT NULL,
                    entry_date TEXT NOT NULL,
                    entry_price REAL NOT NULL,
                    shares INTEGER NOT NULL,
                    stop_price REAL NOT NULL,
                    target_price REAL NOT NULL,
                    exit_date TEXT,
                    exit_price REAL,
                    exit_reason TEXT,
                    pnl_egp REAL,
                    pnl_pct REAL,
                    rr_planned REAL,
                    setup_type TEXT,
                    notes TEXT DEFAULT '',
                    status TEXT DEFAULT 'open',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            conn.commit()
        finally:
            conn.close()
    
    def add_trade(self, ticker: str, entry_date: str, entry_price: float,
                  shares: int, stop_price: float, target_price: float,
                  rr_planned: float, setup_type: str, notes: str = "") -> int:
        """Log a new trade. Returns trade ID."""
        conn = sqlite3.connect(self.db_path)
        try:
            cursor = conn.execute("""
                INSERT INTO trades (ticker, entry_date, entry_price, shares, stop_price,
                                   target_price, rr_planned, setup_type, notes, status)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'open')
            """, (ticker, entry_date, entry_price, shares, stop_price,
                  target_price, rr_planned, setup_type, notes))
            conn.commit()
            return cursor.lastrowid
        finally:
            conn.close()
    
    def close_trade(self, trade_id: int, exit_date: str, exit_price: float,
                    reason: str, notes: str = "") -> Dict:
        """Close a trade and calculate P&L."""
        conn = sqlite3.connect(self.db_path)
        try:
            cursor = conn.execute(
                "SELECT entry_price, shares FROM trades WHERE id = ?", (trade_id,)
            )
            row = cursor.fetchone()
            if not row:
                return {"error": "Trade not found"}
            
            entry_price, shares = row
            pnl = (exit_price - entry_price) * shares
            pnl_pct = (exit_price / entry_price - 1) * 100
            
            conn.execute("""
                UPDATE trades 
                SET exit_date = ?, exit_price = ?, exit_reason = ?,
                    pnl_egp = ?, pnl_pct = ?, status = 'closed', notes = notes || ' | ' || ?
                WHERE id = ?
            """, (exit_date, exit_price, reason, pnl, pnl_pct, notes, trade_id))
            conn.commit()
            
            return {
                "trade_id": trade_id,
                "pnl_egp": round(pnl, 2),
                "pnl_pct": round(pnl_pct, 2),
                "exit_price": exit_price,
            }
        finally:
            conn.close()
    
    def get_open_trades(self) -> List[Trade]:
        """Return all open trades."""
        conn = sqlite3.connect(self.db_path)
        try:
            cursor = conn.execute(
                "SELECT * FROM trades WHERE status = 'open' ORDER BY entry_date DESC"
            )
            return [self._row_to_trade(row) for row in cursor.fetchall()]
        finally:
            conn.close()
    
    def get_closed_trades(self, days: int = 90) -> List[Trade]:
        """Return closed trades from last N days."""
        conn = sqlite3.connect(self.db_path)
        try:
            cursor = conn.execute("""
                SELECT * FROM trades 
                WHERE status = 'closed' 
                AND entry_date >= date('now', '-{} days')
                ORDER BY entry_date DESC
            """.format(days))
            return [self._row_to_trade(row) for row in cursor.fetchall()]
        finally:
            conn.close()
    
    def get_stats(self, days: int = 90) -> Dict:
        """Return trading statistics."""
        conn = sqlite3.connect(self.db_path)
        try:
            cursor = conn.execute("""
                SELECT 
                    COUNT(*) as total,
                    SUM(CASE WHEN pnl_egp > 0 THEN 1 ELSE 0 END) as wins,
                    SUM(CASE WHEN pnl_egp < 0 THEN 1 ELSE 0 END) as losses,
                    SUM(CASE WHEN pnl_egp = 0 THEN 1 ELSE 0 END) as breakeven,
                    AVG(pnl_pct) as avg_pnl_pct,
                    AVG(CASE WHEN pnl_egp > 0 THEN pnl_pct END) as avg_win_pct,
                    AVG(CASE WHEN pnl_egp < 0 THEN pnl_pct END) as avg_loss_pct,
                    SUM(pnl_egp) as total_pnl,
                    AVG(rr_planned) as avg_rr_planned,
                    MAX(CASE WHEN pnl_egp > 0 THEN pnl_pct END) as best_trade,
                    MIN(CASE WHEN pnl_egp < 0 THEN pnl_pct END) as worst_trade
                FROM trades 
                WHERE status = 'closed' 
                AND entry_date >= date('now', '-{} days')
            """.format(days))
            
            row = cursor.fetchone()
            total = row[0] or 0
            wins = row[1] or 0
            losses = row[2] or 0
            breakeven = row[3] or 0
            
            win_rate = round(wins / total * 100, 1) if total > 0 else 0
            avg_win = round(row[5] or 0, 2)
            avg_loss = round(row[6] or 0, 2)
            
            # Expectancy = (Win% * Avg Win) - (Loss% * |Avg Loss|)
            expectancy = 0
            if total > 0:
                win_pct = wins / total
                loss_pct = losses / total
                expectancy = round(win_pct * avg_win - loss_pct * abs(avg_loss), 2)
            
            # Profit factor = Gross Profit / Gross Loss
            cursor2 = conn.execute("""
                SELECT 
                    SUM(CASE WHEN pnl_egp > 0 THEN pnl_egp ELSE 0 END) as gross_profit,
                    SUM(CASE WHEN pnl_egp < 0 THEN pnl_egp ELSE 0 END) as gross_loss
                FROM trades 
                WHERE status = 'closed' 
                AND entry_date >= date('now', '-{} days')
            """.format(days))
            gp, gl = cursor2.fetchone()
            profit_factor = round(abs(gp) / abs(gl), 2) if gl and gl != 0 else float('inf') if gp and gp > 0 else 0
            
            return {
                "total_trades": total,
                "win_rate": win_rate,
                "wins": wins,
                "losses": losses,
                "breakeven": breakeven,
                "avg_pnl_pct": round(row[4] or 0, 2),
                "avg_win_pct": avg_win,
                "avg_loss_pct": avg_loss,
                "total_pnl_egp": round(row[7] or 0, 2),
                "avg_rr_planned": round(row[8] or 0, 2),
                "best_trade_pct": round(row[9] or 0, 2),
                "worst_trade_pct": round(row[10] or 0, 2),
                "expectancy_pct": expectancy,
                "profit_factor": profit_factor,
            }
        finally:
            conn.close()
    
    def _row_to_trade(self, row) -> Trade:
        return Trade(
            id=row[0],
            ticker=row[1],
            entry_date=row[2],
            entry_price=row[3],
            shares=row[4],
            stop_price=row[5],
            target_price=row[6],
            exit_date=row[7],
            exit_price=row[8],
            exit_reason=row[9],
            pnl_egp=row[10],
            pnl_pct=row[11],
            rr_planned=row[12],
            setup_type=row[13],
            notes=row[14],
            status=row[15],
        )
    
    def delete_trade(self, trade_id: int):
        conn = sqlite3.connect(self.db_path)
        try:
            conn.execute("DELETE FROM trades WHERE id = ?", (trade_id,))
            conn.commit()
        finally:
            conn.close()
    
    def export_csv(self, filepath: str):
        """Export all trades to CSV."""
        import csv
        conn = sqlite3.connect(self.db_path)
        try:
            cursor = conn.execute("SELECT * FROM trades ORDER BY entry_date DESC")
            rows = cursor.fetchall()
            columns = [description[0] for description in cursor.description]
            
            with open(filepath, 'w', newline='') as f:
                writer = csv.writer(f)
                writer.writerow(columns)
                writer.writerows(rows)
        finally:
            conn.close()


if __name__ == "__main__":
    # Test
    journal = TradeJournal()
    
    # Add a test trade
    tid = journal.add_trade("COMI.EGX", "2025-06-01", 72.20, 300, 69.50, 76.50, 2.3, "trend_pullback")
    print(f"Added trade ID: {tid}")
    
    # Close it
    result = journal.close_trade(tid, "2025-06-05", 75.80, "target", "First target hit")
    print(f"Closed: {result}")
    
    # Stats
    stats = journal.get_stats(days=365)
    print(f"\nStats: {json.dumps(stats, indent=2)}")
