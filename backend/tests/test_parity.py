"""
tests/test_parity.py - offline tests for M5 (diagnostic model cross-checks).
"""
from __future__ import annotations

from parity import ParityResult, cross_check_price, implied_rate_from_parity


def test_parity_implied_rate_valid():
    # C=10, P=2, S=100, K=90, T=1 => lhs=8, parity_arg=92, ratio=92/90>1, r = -ln(1.0222)/1 <0
    res = implied_rate_from_parity(call_price=10.0, put_price=2.0, spot=100.0, strike=90.0, years=1.0)
    assert res.valid is True
    assert res.lhs == 8.0
    assert res.rhs == 100.0
    assert res.implied_rate is not None
    expected = -__import__("math").log(92.0 / 90.0)
    assert abs(res.implied_rate - expected) < 1e-9


def test_parity_missing_call_price():
    res = implied_rate_from_parity(call_price=None, put_price=2.0, spot=100.0, strike=90.0, years=1.0)
    assert res.valid is True  # None treated as 0
    assert res.lhs == -2.0


def test_parity_nonpositive_spot():
    res = implied_rate_from_parity(call_price=10.0, put_price=2.0, spot=0.0, strike=90.0, years=1.0)
    assert res.valid is False
    assert res.implied_rate is None


def test_parity_nonpositive_strike():
    res = implied_rate_from_parity(call_price=10.0, put_price=2.0, spot=100.0, strike=0.0, years=1.0)
    assert res.valid is False


def test_parity_zero_years():
    res = implied_rate_from_parity(call_price=10.0, put_price=2.0, spot=100.0, strike=90.0, years=0.0)
    assert res.valid is False


def test_parity_argument_not_positive():
    # C=200, P=0, S=100, K=90 => parity_arg = 100 - 200 = -100 <= 0 -> invalid
    res = implied_rate_from_parity(call_price=200.0, put_price=0.0, spot=100.0, strike=90.0, years=1.0)
    assert res.valid is False
    assert res.lhs == 200.0


def test_cross_check_within_tolerance():
    r = cross_check_price(price_a=10.0, price_b=10.05, tolerance=0.01)  # 0.5% diff
    assert abs(r["abs_diff"] - 0.05) < 1e-9
    assert r["within_tolerance"] is True


def test_cross_check_outside_tolerance():
    r = cross_check_price(price_a=10.0, price_b=11.0, tolerance=0.01)  # 10% diff
    assert r["within_tolerance"] is False


def test_cross_check_missing_price():
    r = cross_check_price(price_a=None, price_b=10.0, tolerance=0.01)
    assert r["within_tolerance"] is None
    assert r["reason"] == "missing_price"
