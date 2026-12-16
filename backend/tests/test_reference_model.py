"""
tests/test_reference_model.py - cross-checks reference_model.py against calculator.py.

Every test asserts that the independent implementation (numerical integration +
finite differences + bisection) matches calculator.py (math.erf + analytical +
Brent) within documented tolerances.
"""
from __future__ import annotations

from datetime import date

import pytest

import calculator
from reference_model import (
    PRICE_TOL,
    GREEKS_TOL,
    IV_TOL,
    bs_price_ref,
    greeks_ref,
    implied_volatility_ref,
)

# Representative option scenarios: (S, K, T, r, sigma, q, option_type)
CASES = [
    (100.0, 100.0, 1.0, 0.05, 0.20, 0.0, "call"),
    (100.0, 100.0, 1.0, 0.05, 0.20, 0.0, "put"),
    (95.0, 100.0, 0.5, 0.03, 0.35, 0.02, "call"),
    (105.0, 100.0, 0.25, 0.04, 0.15, 0.01, "put"),
    (50.0, 60.0, 2.0, 0.02, 0.50, 0.0, "call"),
    (200.0, 180.0, 0.75, 0.06, 0.25, 0.03, "put"),
    (1000.0, 1000.0, 0.1, 0.01, 0.10, 0.0, "call"),
    (1000.0, 1000.0, 0.1, 0.01, 0.10, 0.0, "put"),
]


def test_bs_price_matches_calculator():
    for S, K, T, r, sigma, q, opt in CASES:
        ref = bs_price_ref(S, K, T, r, sigma, opt, q)
        calc = calculator.bs_price(S, K, T, r, sigma, opt, q)
        assert abs(ref - calc) <= PRICE_TOL, f"{opt} S={S} K={K} T={T}: {ref} vs {calc}"


def test_greeks_match_calculator():
    for S, K, T, r, sigma, q, opt in CASES:
        ref = greeks_ref(S, K, T, r, sigma, opt, q)
        calc = calculator.greeks(S, K, T, r, sigma, opt, q)
        for field in ("delta", "gamma", "theta", "vega"):
            assert abs(ref[field] - getattr(calc, field)) <= GREEKS_TOL, (
                f"{field} {opt} S={S} K={K}: {ref[field]} vs {getattr(calc, field)}"
            )


def test_implied_volatility_matches_calculator():
    # Generate prices via calculator, then recover IV via both implementations
    for S, K, T, r, sigma, q, opt in CASES:
        price = calculator.bs_price(S, K, T, r, sigma, opt, q)
        ref_iv = implied_volatility_ref(price, S, K, T, r, opt, q)
        calc_iv = calculator.implied_volatility(price, S, K, T, r, opt, q)
        assert ref_iv is not None, f"ref IV returned None for {opt} S={S} K={K}"
        assert calc_iv is not None, f"calc IV returned None for {opt} S={S} K={K}"
        assert abs(ref_iv - calc_iv) <= IV_TOL, f"IV {opt}: {ref_iv} vs {calc_iv}"


def test_implied_volatility_none_for_invalid():
    # Price below intrinsic -> IV undefined in both
    assert implied_volatility_ref(-1.0, 100.0, 100.0, 1.0, 0.05, "call") is None
    assert calculator.implied_volatility(-1.0, 100.0, 100.0, 1.0, 0.05, "call") is None

    # Expired option -> IV undefined in both
    assert implied_volatility_ref(10.0, 100.0, 100.0, 0.0, 0.05, "call") is None
    assert calculator.implied_volatility(10.0, 100.0, 100.0, 0.0, 0.05, "call") is None


def test_degenerate_case_zero_time():
    S, K, r, sigma, q = 100.0, 100.0, 0.05, 0.20, 0.0
    ref = bs_price_ref(S, K, 0.0, r, sigma, "call", q)
    calc = calculator.bs_price(S, K, 0.0, r, sigma, "call", q)
    assert abs(ref - calc) <= PRICE_TOL
    assert ref == max(S - K, 0.0)


def test_year_fraction_still_from_calculator():
    # year_fraction lives in calculator; reference model doesn't reimplement it
    today = date(2026, 11, 24)
    expiry = date(2026, 12, 24)
    assert calculator.year_fraction(expiry, today) == 30 / 365
