"""
tests/test_liquidity.py - offline tests for M4 (liquidity analytics).
"""
from __future__ import annotations

from liquidity import compute_liquidity_metrics


def _leg(
    *,
    volume=0,
    open_interest=0,
    trades=0,
    bid_volume=0,
    ask_volume=0,
    spread_rel=None,
    traded=False,
):
    return {
        "volume": volume,
        "open_interest": open_interest,
        "trades": trades,
        "bid_volume": bid_volume,
        "ask_volume": ask_volume,
        "spread_rel": spread_rel,
        "traded": traded,
    }


def _chains(legs):
    """legs: list of per-side dicts; each becomes one row with call=leg, put=None."""
    return {
        "UA1:2026-12-01": {
            "underlying": {},
            "rows": [{"strike": 1000.0 + i, "call": leg, "put": None} for i, leg in enumerate(legs)],
        }
    }


def test_empty_chains_returns_zeros():
    m = compute_liquidity_metrics({}, liq_max_spread=0.10)
    assert m["total_volume"] == 0
    assert m["total_open_interest"] == 0
    assert m["total_trades"] == 0
    assert m["total_depth"] == 0
    assert m["avg_spread_rel"] is None
    assert m["traded_contracts"] == 0
    assert m["total_contracts"] == 0
    assert m["traded_ratio"] == 0.0
    assert m["liquid_contracts"] == 0
    assert m["tight_spread_contracts"] == 0


def test_single_chain_aggregates_call_and_put():
    chains = _chains([
        _leg(volume=500, open_interest=2000, trades=25, bid_volume=100, ask_volume=120,
             spread_rel=0.02, traded=True),
        _leg(volume=300, open_interest=1500, trades=10, bid_volume=80, ask_volume=90,
             spread_rel=0.04, traded=True),
    ])
    m = compute_liquidity_metrics(chains, liq_max_spread=0.10)
    assert m["total_volume"] == 800
    assert m["total_open_interest"] == 3500
    assert m["total_trades"] == 35
    assert m["total_depth"] == 100 + 120 + 80 + 90
    assert m["avg_spread_rel"] == round((0.02 + 0.04) / 2, 4)
    assert m["traded_contracts"] == 2
    assert m["total_contracts"] == 2
    assert m["traded_ratio"] == 1.0


def test_avg_spread_rel_ignores_none_and_nontraded():
    chains = _chains([
        _leg(spread_rel=0.02, traded=True),
        _leg(spread_rel=None, traded=True),   # no spread -> excluded from avg
        _leg(spread_rel=0.06, traded=False),   # not traded -> still included in avg (spread exists)
    ])
    m = compute_liquidity_metrics(chains, liq_max_spread=0.10)
    assert m["avg_spread_rel"] == round((0.02 + 0.06) / 2, 4)


def test_traded_ratio():
    chains = _chains([
        _leg(traded=True),
        _leg(traded=False),
        _leg(traded=False),
    ])
    m = compute_liquidity_metrics(chains, liq_max_spread=0.10)
    assert m["traded_contracts"] == 1
    assert m["total_contracts"] == 3
    assert m["traded_ratio"] == round(1 / 3, 4)


def test_liquid_contracts_threshold():
    chains = _chains([
        _leg(volume=0),       # below min_volume=1
        _leg(volume=1),       # == min_volume
        _leg(volume=500),     # above
    ])
    m = compute_liquidity_metrics(chains, liq_min_volume=1, liq_max_spread=0.10)
    assert m["liquid_contracts"] == 2


def test_tight_spread_contracts_threshold():
    chains = _chains([
        _leg(spread_rel=0.05),   # <= 0.10
        _leg(spread_rel=0.15),   # > 0.10
        _leg(spread_rel=None),   # no spread
    ])
    m = compute_liquidity_metrics(chains, liq_max_spread=0.10)
    assert m["tight_spread_contracts"] == 1


def test_missing_fields_treated_as_zero():
    chains = _chains([{}])  # leg with no fields at all
    m = compute_liquidity_metrics(chains, liq_max_spread=0.10)
    assert m["total_volume"] == 0
    assert m["total_open_interest"] == 0
    assert m["total_trades"] == 0
    assert m["total_depth"] == 0
    assert m["total_contracts"] == 1
