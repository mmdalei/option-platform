---
name: market-sample-workflow
description: Use whenever a step needs real TSETMC data: how to request a sample from the Owner, audit it, record verified facts, and turn rows into small test fixtures.
---
# Market sample workflow
The sandbox cannot reach TSETMC. Real data comes only from the Owner's laptop.
1. Request: give the Owner a numbered PowerShell block (from backend/, venv active, no VPN): `python -m tools.probe_tsetmc`. Ask for the local time and whether the market was open. For intraday questions ask for two samples at least 30 minutes apart.
2. Audit (read-only). Put scripts in backend/tools/audit/ (code only, never data) and start each with `sys.stdout.reconfigure(encoding="utf-8")` so Persian text does not crash on Windows. Standard report per side (call/put):
   - legs, traded, carried (volume 0 but last > 0), one-sided books, crossed books, bid = 1;
   - relative-spread distribution (<=5%, 10%, 25%, 50%, 100%) for untraded two-sided legs;
   - two-sample comparison: legs with volume increase, last changed without volume (must be 0), books that changed;
   - put-call parity implied rate per underlying and expiry (diagnostic only; never feeds the model).
3. Facts: never edit AGENTS.md section 7 on your own. Propose lines tagged [Verified] or [Hypothesis] with sample date and counts in the report; add them after the Owner agrees.
4. Fixtures: when a test needs real rows, ask the Owner for a sample, then write a script that selects at most 50 raw rows covering: traded two-sided, traded one-sided, carried price (last = close = yesterday, volume 0), untraded narrow two-sided, untraded wide (bid = 1, huge ask), near-expiry. Save the rows unmodified to backend/tests/fixtures/tsetmc_rows_<YYYYMMDD>.json. Tests read fixtures only, never backend/samples/. Each test docstring names the real contract (symbol, date) it came from.
