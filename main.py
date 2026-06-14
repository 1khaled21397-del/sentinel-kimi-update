import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from datetime import datetime, timedelta

# Page config
st.set_page_config(
    page_title="Sentinel-EGX v5.0",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .main-header { font-size: 2.5rem; font-weight: bold; color: #1f77b4; }
    .sub-header { font-size: 1.2rem; color: #666; }
    .setup-card { background-color: #f0f2f6; padding: 1rem; border-radius: 0.5rem; margin: 0.5rem 0; }
    .metric-positive { color: #28a745; font-weight: bold; }
    .metric-negative { color: #dc3545; font-weight: bold; }
    .metric-neutral { color: #6c757d; }
    .disclaimer { background-color: #fff3cd; padding: 1rem; border-radius: 0.5rem; border-left: 4px solid #ffc107; }
</style>
""", unsafe_allow_html=True)

# Sidebar - Account & Risk Settings
st.sidebar.markdown("## ⚙️ Account Settings")
account_size = st.sidebar.number_input(
    "Account Size (EGP)",
    min_value=1000,
    max_value=100_000_000,
    value=100_000,
    step=1000,
    help="Your total trading capital in Egyptian Pounds"
)

risk_per_trade = st.sidebar.slider(
    "Risk per Trade (%)",
    min_value=0.1,
    max_value=5.0,
    value=1.0,
    step=0.1,
    help="Percentage of account to risk on each trade"
)

max_position = st.sidebar.slider(
    "Max Position Size (%)",
    min_value=1.0,
    max_value=50.0,
    value=10.0,
    step=1.0,
    help="Maximum percentage of account in a single stock"
)

st.sidebar.markdown("---")
st.sidebar.markdown("### 📊 Market Settings")
lot_size = st.sidebar.selectbox("Lot Size", [100, 50, 1], index=0)

st.sidebar.markdown("---")
st.sidebar.markdown("### 🔄 Data")
if st.sidebar.button("🗑️ Clear Cache"):
    from data_fetcher import clear_cache
    clear_cache()
    st.sidebar.success("Cache cleared!")

# Import modules
from data_fetcher import fetch_ticker, get_cache_stats
from technical_engine import compute_indicators, get_latest_snapshot
from setup_finder import find_setup, scan_universe, SETUP_CONFIG
from position_sizer import calculate_position_size, format_position_size
from trade_journal import TradeJournal

# Initialize journal
journal = TradeJournal()

# EGX Ticker Universe (top 50 liquid names for demo)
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
    "ELSH.EGX", "SVCE.EGX", "AMER.EGX", "GTHE.EGX", "SUGR.EGX"
]

# Main Header
st.markdown('<p class="main-header">🛡️ Sentinel-EGX v5.0</p>', unsafe_allow_html=True)
st.markdown('<p class="sub-header">Honest Technical Setup Finder for the Egyptian Exchange</p>', unsafe_allow_html=True)

# Disclaimer
st.markdown("""
<div class="disclaimer">
<strong>⚠️ Disclaimer:</strong> This tool does NOT predict stock prices. It identifies technical setups 
based on historical patterns. Past performance does not guarantee future results. 
You are responsible for your own trading decisions. Start with paper trading.
</div>
""", unsafe_allow_html=True)

# Tabs
tab1, tab2, tab3 = st.tabs(["🔍 Scanner", "📈 Trade Setup", "📋 Portfolio & Journal"])

# ==================== TAB 1: SCANNER ====================
with tab1:
    st.markdown("### 🔍 EGX Universe Scanner")
    st.markdown("Scan for trend-pullback setups with R/R ≥ 2:1")
    
    col1, col2, col3 = st.columns([1, 1, 1])
    with col1:
        scan_limit = st.selectbox("Max Tickers to Scan", [10, 20, 30, 50], index=1)
    with col2:
        min_rr = st.slider("Min R/R Ratio", 1.5, 5.0, 2.0, 0.1)
    with col3:
        st.markdown("<br>", unsafe_allow_html=True)
        scan_button = st.button("🚀 Scan Universe", type="primary", use_container_width=True)
    
    if scan_button:
        tickers_to_scan = EGX_TICKERS[:scan_limit]
        
        progress_bar = st.progress(0)
        status_text = st.empty()
        
        setups_found = []
        
        for i, ticker in enumerate(tickers_to_scan):
            progress = (i + 1) / len(tickers_to_scan)
            progress_bar.progress(min(progress, 0.99))
            status_text.text(f"Scanning {ticker}... ({i+1}/{len(tickers_to_scan)})")
            
            try:
                df = fetch_ticker(ticker, period="2y")
                if df is None or len(df) < SETUP_CONFIG["min_bars"]:
                    continue
                
                df = compute_indicators(df)
                setup = find_setup(df, ticker, account_size_egp=account_size)
                
                if setup and setup.rr_ratio >= min_rr:
                    setups_found.append(setup)
            except Exception as e:
                continue
        
        progress_bar.empty()
        status_text.empty()
        
        if setups_found:
            st.success(f"Found {len(setups_found)} valid setup(s)")
            
            # Create summary table
            data = []
            for s in setups_found:
                data.append({
                    "Ticker": s.ticker,
                    "Price": f"{s.current_price:.2f}",
                    "Entry": f"{s.entry_low:.2f} - {s.entry_high:.2f}",
                    "Stop": f"{s.stop_loss:.2f}",
                    "Target": f"{s.target_1:.2f}",
                    "R/R": f"{s.rr_ratio:.1f}",
                    "RSI": s.indicators["rsi"],
                    "Volume": f"{s.indicators['volume_ratio']:.1f}x",
                    "Position": f"EGP {s.position_value_egp:,.0f}",
                    "Risk": f"{s.risk_pct_of_account:.2f}%"
                })
            
            df_summary = pd.DataFrame(data)
            st.dataframe(df_summary, use_container_width=True, hide_index=True)
            
            # Detailed cards
            st.markdown("---")
            st.markdown("### 📋 Setup Details")
            
            for s in setups_found:
                with st.expander(f"{s.ticker} — R/R {s.rr_ratio:.1f}:1 | Entry {s.entry_low:.2f}-{s.entry_high:.2f}"):
                    c1, c2, c3, c4 = st.columns(4)
                    with c1:
                        st.metric("Current", f"{s.current_price:.2f}")
                    with c2:
                        st.metric("Stop", f"{s.stop_loss:.2f}", delta=f"-{((s.stop_loss/s.current_price-1)*100):.1f}%", delta_color="inverse")
                    with c3:
                        st.metric("Target", f"{s.target_1:.2f}", delta=f"+{((s.target_1/s.current_price-1)*100):.1f}%")
                    with c4:
                        st.metric("R/R", f"{s.rr_ratio:.1f}:1")
                    
                    st.markdown("**Rationale:**")
                    for r in s.rationale:
                        st.markdown(f"- {r}")
                    
                    if st.button(f"📝 Log Trade: {s.ticker}", key=f"log_{s.ticker}"):
                        tid = journal.add_trade(
                            ticker=s.ticker,
                            entry_date=s.date,
                            entry_price=(s.entry_low + s.entry_high) / 2,
                            shares=s.shares,
                            stop_price=s.stop_loss,
                            target_price=s.target_1,
                            rr_planned=s.rr_ratio,
                            setup_type=s.setup_type,
                            notes=f"Scanner entry. R/R {s.rr_ratio}:1"
                        )
                        st.success(f"Trade logged! ID: {tid}")
        else:
            st.warning("No setups found matching criteria. Try adjusting filters or wait for better market conditions.")

# ==================== TAB 2: TRADE SETUP ====================
with tab2:
    st.markdown("### 📈 Single Stock Analysis")
    
    col1, col2 = st.columns([1, 2])
    
    with col1:
        selected_ticker = st.selectbox("Select Ticker", EGX_TICKERS, index=0)
        analyze_btn = st.button("🔬 Analyze", type="primary", use_container_width=True)
    
    if analyze_btn:
        with st.spinner(f"Fetching data for {selected_ticker}..."):
            df = fetch_ticker(selected_ticker, period="2y")
        
        if df is None:
            st.error(f"❌ No data available for {selected_ticker}. Ticker may be delisted or unavailable on Yahoo Finance.")
        else:
            df = compute_indicators(df)
            setup = find_setup(df, selected_ticker, account_size_egp=account_size)
            snap = get_latest_snapshot(df)
            
            # Chart
            fig = make_subplots(
                rows=3, cols=1,
                shared_xaxes=True,
                vertical_spacing=0.05,
                row_heights=[0.6, 0.2, 0.2],
                subplot_titles=(f"{selected_ticker} Price", "Volume", "RSI")
            )
            
            # Price chart
            fig.add_trace(go.Candlestick(
                x=df["date"],
                open=df["open"],
                high=df["high"],
                low=df["low"],
                close=df["close"],
                name="Price"
            ), row=1, col=1)
            
            # EMAs
            fig.add_trace(go.Scatter(x=df["date"], y=df["ema_20"], mode="lines", name="EMA20", line=dict(color="orange", width=1)), row=1, col=1)
            fig.add_trace(go.Scatter(x=df["date"], y=df["ema_50"], mode="lines", name="EMA50", line=dict(color="blue", width=1)), row=1, col=1)
            fig.add_trace(go.Scatter(x=df["date"], y=df["sma_200"], mode="lines", name="SMA200", line=dict(color="red", width=1)), row=1, col=1)
            
            # Setup levels if valid
            if setup and setup.valid:
                fig.add_hline(y=setup.entry_low, line_dash="dash", line_color="green", annotation_text="Entry", row=1, col=1)
                fig.add_hline(y=setup.stop_loss, line_dash="dash", line_color="red", annotation_text="Stop", row=1, col=1)
                fig.add_hline(y=setup.target_1, line_dash="dash", line_color="green", annotation_text="Target", row=1, col=1)
            
            # Volume
            colors = ["green" if c >= o else "red" for c, o in zip(df["close"], df["open"])]
            fig.add_trace(go.Bar(x=df["date"], y=df["volume"], marker_color=colors, name="Volume"), row=2, col=1)
            fig.add_trace(go.Scatter(x=df["date"], y=df["volume_sma_20"], mode="lines", name="Vol SMA20", line=dict(color="gray", width=1)), row=2, col=1)
            
            # RSI
            fig.add_trace(go.Scatter(x=df["date"], y=df["rsi_14"], mode="lines", name="RSI", line=dict(color="purple", width=1)), row=3, col=1)
            fig.add_hline(y=70, line_dash="dash", line_color="red", row=3, col=1)
            fig.add_hline(y=30, line_dash="dash", line_color="green", row=3, col=1)
            
            fig.update_layout(
                height=700,
                showlegend=True,
                xaxis_rangeslider_visible=False,
                title_text=f"{selected_ticker} — Technical Analysis"
            )
            
            st.plotly_chart(fig, use_container_width=True)
            
            # Indicators summary
            st.markdown("### 📊 Current Indicators")
            ic1, ic2, ic3, ic4, ic5 = st.columns(5)
            with ic1:
                trend_color = "green" if snap.get("trend_bull") else "red"
                st.metric("Trend", "Bullish" if snap.get("trend_bull") else "Bearish")
            with ic2:
                st.metric("RSI", f"{snap.get('rsi_14', 'N/A')}")
            with ic3:
                st.metric("Volume", f"{snap.get('volume_ratio', 'N/A')}x")
            with ic4:
                st.metric("ATR", f"{snap.get('atr_14', 'N/A')}")
            with ic5:
                st.metric("MACD Hist", f"{snap.get('macd_hist', 'N/A')}")
            
            # Setup or No Setup
            st.markdown("---")
            if setup and setup.valid:
                st.success(f"✅ VALID SETUP — {setup.setup_type}")
                
                sc1, sc2, sc3, sc4 = st.columns(4)
                with sc1:
                    st.metric("Entry Zone", f"{setup.entry_low:.2f} - {setup.entry_high:.2f}")
                with sc2:
                    st.metric("Stop Loss", f"{setup.stop_loss:.2f}")
                with sc3:
                    st.metric("Target", f"{setup.target_1:.2f}")
                with sc4:
                    st.metric("R/R Ratio", f"{setup.rr_ratio:.1f}:1")
                
                st.markdown("**Position Size:**")
                st.code(format_position_size(calculate_position_size(
                    account_size_egp=account_size,
                    entry_price=(setup.entry_low + setup.entry_high) / 2,
                    stop_price=setup.stop_loss,
                    risk_per_trade_pct=risk_per_trade,
                    max_position_pct=max_position,
                    lot_size=lot_size
                )))
                
                st.markdown("**Rationale:**")
                for r in setup.rationale:
                    st.markdown(f"- {r}")
                
                if st.button("📝 Log This Trade", type="primary"):
                    tid = journal.add_trade(
                        ticker=setup.ticker,
                        entry_date=setup.date,
                        entry_price=(setup.entry_low + setup.entry_high) / 2,
                        shares=setup.shares,
                        stop_price=setup.stop_loss,
                        target_price=setup.target_1,
                        rr_planned=setup.rr_ratio,
                        setup_type=setup.setup_type,
                        notes=f"Manual analysis. R/R {setup.rr_ratio}:1"
                    )
                    st.success(f"Trade logged! ID: {tid}")
            else:
                st.warning("❌ No valid setup for this ticker right now.")
                st.markdown("Possible reasons:")
                st.markdown("- Not in uptrend (EMA50 < SMA200)")
                st.markdown("- RSI outside 30-70 range")
                st.markdown("- Volume below average")
                st.markdown("- Price too far from EMA20")
                st.markdown("- Risk/Reward below 2:1")

# ==================== TAB 3: PORTFOLIO & JOURNAL ====================
with tab3:
    st.markdown("### 📋 Trade Journal & Performance")
    
    # Stats
    stats = journal.get_stats(days=365)
    
    st.markdown("#### 📈 Performance Summary (All Time)")
    sc1, sc2, sc3, sc4, sc5, sc6 = st.columns(6)
    with sc1:
        st.metric("Total Trades", stats["total_trades"])
    with sc2:
        st.metric("Win Rate", f"{stats['win_rate']:.1f}%")
    with sc3:
        st.metric("Avg Win", f"+{stats['avg_win_pct']:.1f}%")
    with sc4:
        st.metric("Avg Loss", f"{stats['avg_loss_pct']:.1f}%")
    with sc5:
        color = "green" if stats["expectancy_pct"] > 0 else "red"
        st.metric("Expectancy", f"{stats['expectancy_pct']:+.2f}%")
    with sc6:
        color = "green" if stats["total_pnl_egp"] > 0 else "red"
        st.metric("Total P&L", f"EGP {stats['total_pnl_egp']:,.0f}")
    
    st.markdown("---")
    
    # Open Trades
    st.markdown("#### 🔓 Open Trades")
    open_trades = journal.get_open_trades()
    
    if open_trades:
        for trade in open_trades:
            with st.container():
                c1, c2, c3, c4, c5 = st.columns([2, 2, 2, 2, 2])
                with c1:
                    st.markdown(f"**{trade.ticker}**")
                    st.caption(f"Entry: {trade.entry_date}")
                with c2:
                    st.markdown(f"**{trade.shares} shares** @ {trade.entry_price:.2f}")
                with c3:
                    st.markdown(f"Stop: {trade.stop_price:.2f}")
                with c4:
                    st.markdown(f"Target: {trade.target_price:.2f}")
                with c5:
                    with st.popover("Close Trade"):
                        exit_price = st.number_input(f"Exit Price ({trade.ticker})", min_value=0.01, value=trade.entry_price, step=0.01, key=f"exit_price_{trade.id}")
                        exit_reason = st.selectbox("Reason", ["target", "stop", "manual", "time"], key=f"reason_{trade.id}")
                        notes = st.text_input("Notes", key=f"notes_{trade.id}")
                        if st.button("Confirm Close", key=f"close_{trade.id}"):
                            result = journal.close_trade(trade.id, datetime.now().strftime("%Y-%m-%d"), exit_price, exit_reason, notes)
                            if "error" not in result:
                                st.success(f"Closed! P&L: EGP {result['pnl_egp']:,.2f} ({result['pnl_pct']:+.2f}%)")
                                st.rerun()
                            else:
                                st.error(result["error"])
                st.markdown("---")
    else:
        st.info("No open trades. Use the Scanner or Trade Setup tabs to find and log trades.")
    
    # Closed Trades
    st.markdown("#### 📜 Recent Closed Trades")
    closed_trades = journal.get_closed_trades(days=90)
    
    if closed_trades:
        data = []
        for t in closed_trades:
            data.append({
                "Ticker": t.ticker,
                "Entry": f"{t.entry_price:.2f}",
                "Exit": f"{t.exit_price:.2f}",
                "P&L": f"{t.pnl_egp:+.0f} EGP" if t.pnl_egp else "",
                "P&L%": f"{t.pnl_pct:+.1f}%" if t.pnl_pct else "",
                "Reason": t.exit_reason or "",
                "Date": t.entry_date,
            })
        st.dataframe(pd.DataFrame(data), use_container_width=True, hide_index=True)
    else:
        st.info("No closed trades yet. Start logging and closing trades to see your performance.")
    
    # Export
    st.markdown("---")
    if st.button("📥 Export Trade Log (CSV)"):
        import tempfile
        export_path = tempfile.mktemp(suffix=".csv")
        journal.export_csv(export_path)
        with open(export_path, "rb") as f:
            st.download_button(
                label="Download CSV",
                data=f,
                file_name=f"sentinel_trades_{datetime.now().strftime('%Y%m%d')}.csv",
                mime="text/csv"
            )

# Footer
st.markdown("---")
st.caption("Sentinel-EGX v5.0 | Built for honest trading. No predictions. No AI fantasy. Just clean data, clear rules, and honest tracking.")
