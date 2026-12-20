---
name: quant-verification
description: Checklist for any change to pricing, IV, Greeks or price selection. Use before committing changes in calculator.py, chain_builder.py or quality.py.
---
# Quant verification
Run every check that applies; report which passed and which did not run.
1. Round trip: over a grid of moneyness (0.6-1.4), expiry (3-90 days), sigma (0.10-2.00), call and put: price(sigma) -> implied vol -> sigma within 1e-6.
2. Model parity: C - P = S*exp(-qT) - K*exp(-rT).
3. Greeks vs finite differences (bump and reprice) for delta, gamma, vega, theta, with stated tolerances.
4. Price bounds: a market price below the no-arbitrage lower bound or above the upper bound gives iv = None with a reason. Never clip or "repair" it silently.
5. Edge cases: T <= 0, S <= 0, price <= 0, deep ITM (vega near 0: flag IV as unstable), IV touching the search bracket (IV_MIN/IV_MAX) gives None, never a boundary value.
6. Units: prices in rials; contract size (1000) applies only to payoff, margin and notional, never inside IV; the day-count convention matches config.py and is stated in the test.
7. Before changing any default (price basis, threshold, r): run a read-only experiment on a real sample (see market-sample-workflow), show before/after counts of legs with IV and the call-vs-put gap, and let the Owner decide.
8. Property-based tests (e.g. hypothesis) are welcome, but adding a dev dependency needs the Owner's OK.
