# Contributing to Sentinel-EGX

Thank you for your interest in contributing! This project is built on the principle of **honest trading** — no fake AI, no synthetic data, no over-engineering.

## How Can I Contribute?

### Reporting Bugs

- Use the [Bug Report](https://github.com/yourusername/sentinel-egx/issues/new?template=bug_report.md) template
- Include the ticker, date, and steps to reproduce
- Check if the issue is related to data source limitations (Yahoo Finance sometimes misses EGX data)

### Suggesting Features

- Use the [Feature Request](https://github.com/yourusername/sentinel-egx/issues/new?template=feature_request.md) template
- Explain the EGX-specific context if applicable
- Keep it simple — we actively reject over-engineering

### Pull Requests

1. Fork the repository
2. Create a branch: `git checkout -b feature/my-feature` or `fix/my-bug`
3. Make your changes
4. Add or update tests
5. Run the test suite: `pytest tests/`
6. Run the linter: `ruff check . && ruff format .`
7. Commit with clear messages
8. Push and open a Pull Request

## Development Setup

```bash
git clone https://github.com/yourusername/sentinel-egx.git
cd sentinel-egx
pip install -r requirements.txt
pip install pytest ruff
pytest tests/
```

## Code Style

- We use **Ruff** for linting and formatting
- Line length: 120 characters
- Google-style docstrings
- Type hints where practical

## What We Won't Accept

To keep the project honest and maintainable, we will **not** merge:

- ❌ Machine learning price predictions
- ❌ "AI-powered" trading signals
- ❌ Synthetic or backfilled data sources
- ❌ Over-engineered abstractions (e.g., plugin systems, microservices)
- ❌ Code without tests
- ❌ Changes that break the trade journal integrity

## EGX-Specific Contributions

If you are an EGX trader, your domain knowledge is valuable:

- Update the `t0_tickers` list when the exchange changes T+0 eligibility
- Update `price_limits` when EGX revises circuit breaker rules
- Add new liquid tickers to the `tickers` list
- Improve EGX trading calendar handling (Friday/Saturday weekends)

## Questions?

Open a [Discussion](https://github.com/yourusername/sentinel-egx/discussions) or reach out in an issue.

**Trade honest. Build honest.**
