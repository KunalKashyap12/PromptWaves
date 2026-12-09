# Assumptions

- The supplied dataset was unavailable; all current records are synthetic demos.
- Synthetic cutoff is `2099-01-31`; no record after cutoff is allowed.
- Four-week forecast horizon.
- Equal-weighted fallback index is not needed by the synthetic fixture.
- Risk limits are demo defaults: 20% max position, 40% max sector, 20% cash buffer, 15% max drawdown.
- Stress tests are deterministic percentages: market -10%, sector -15%, and gap-down -8%.
