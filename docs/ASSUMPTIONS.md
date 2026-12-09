# Assumptions

- Live Indian market data is fetched via `yfinance` (10 liquid NSE `.NS` tickers + `^NSEI` NIFTY 50 benchmark) and cached in `data/live_nse.json` (with `data/fixtures.json` retained for offline unit tests).
- DataGate cutoff is the latest market snapshot date (`2026-12-09`); no record after cutoff is allowed.
- Four-week forecast horizon, benchmarked against `^NSEI` (NIFTY 50), with equal-weighted basket fallback if `^NSEI` is unavailable.
- Risk limits are: 20% max position, 40% max sector, 20% cash buffer, 15% max drawdown.
- Stress tests are deterministic percentages: market -10%, sector -15%, and gap-down -8%.
