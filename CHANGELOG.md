# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [5.0.0] - 2025-06-14

### Added
- Honest technical setup finder for EGX (Egyptian Exchange)
- Streamlit-based UI with 3 tabs: Scanner, Trade Setup, Portfolio & Journal
- Rule-based setup detection (trend, RSI, volume, ATR, R/R)
- Risk-based position sizing with EGX lot rounding
- SQLite-backed trade journal with P&L analytics
- Walk-forward backtest engine with realistic execution
- Yahoo Finance data fetcher with SQLite caching
- EGX-specific features: T+0/T+1 awareness, price limits, Sunday-Thursday calendar
- MIT License
- GitHub Actions CI (Python 3.10, 3.11, 3.12)
- Comprehensive test suite with pytest
- CONTRIBUTING.md with clear acceptance/rejection criteria
- GitHub issue templates and PR template

### Removed (from v4.2.2)
- ML price prediction (`ml_forecast.py`)
- Gap prediction (`gap_predictor.py`)
- AI sentiment scraper (`sentiment_scraper.py`)
- Over-engineered regime detector (`regime_detector.py`)
- Unvalidated pattern matching (`auto_skills.py`)
- Arbitrary scoring (`overnight_alpha.py`)
- Hedge engine (irrelevant for retail)
- Self-learning module (needs 1000+ trades)
- Complex delta cache (replaced with simple SQLite cache)
- Duplicate backtest (`sentinel_backtest.py`)
- Claude-dependent reports (`sentinel_reports.py`)
- Broken deployment automation (`deploy.yml`)

## [4.2.2] - 2025-06-11

### Note
This version was over-engineered, relied on synthetic data, had silent crashes, and contained non-functional AI prediction modules. It has been superseded by v5.0 which strips the system to honest, working essentials.
