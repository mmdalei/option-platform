"""
parity.py - diagnostic model cross-checks (M5).

Pure functions; no orders, no price predictions. Results are diagnostic only:
they never feed execution and never claim a definitive fair price.

Formulas:
  Put-call parity (European, same strike/expiry):
      C - P = S - K * exp(-r * T)
      => implied risk-free rate r = -ln((S - (C - P)) / K) / T

  Conditions: spot S > 0, strike K > 0, years T > 0,
              and S - (C - P) > 0 (log argument must be positive).
"""
from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class ParityResult:
    implied_rate: float | None      # annual risk-free rate from parity, or None if undefined
    lhs: float                      # C - P
    rhs: float                      # S - K (before discounting)
    valid: bool                     # whether all inputs made parity computable


def implied_rate_from_parity(
    call_price: float | None,
    put_price: float | None,
    spot: float | None,
    strike: float,
    years: float,
) -> ParityResult:
    """
    Implied risk-free rate from put-call parity. Diagnostic only.

    Returns ``valid=False`` when any required input is missing, non-positive,
    or the parity argument would be non-positive.
    """
    lhs = 0.0
    if call_price is not None:
        lhs += call_price
    if put_price is not None:
        lhs -= put_price

    valid = (
        spot is not None and spot > 0
        and strike > 0
        and years > 0
    )

    implied_rate: float | None = None

    if valid:
        parity_arg = spot - lhs
        if parity_arg > 0:
            ratio = parity_arg / strike
            if ratio > 0:
                implied_rate = -math.log(ratio) / years
        else:
            valid = False  # parity argument not positive: arbitrage/noise, cannot solve for r

    return ParityResult(
        implied_rate=implied_rate,
        lhs=lhs,
        rhs=spot if spot is not None else 0.0,
        valid=valid,
    )


def cross_check_price(
    price_a: float | None,
    price_b: float | None,
    tolerance: float,
) -> dict[str, object]:
    """
    Compare two independent model prices for the same contract.

    Returns dict with absolute/relative difference and whether within tolerance.
    Diagnostic only: does not declare which model is right.
    """
    if price_a is None or price_b is None:
        return {
            "abs_diff": None,
            "rel_diff": None,
            "within_tolerance": None,
            "tolerance": tolerance,
            "reason": "missing_price",
        }
    abs_diff = abs(price_a - price_b)
    rel_diff = abs_diff / price_b if price_b else None
    return {
        "abs_diff": abs_diff,
        "rel_diff": rel_diff,
        "within_tolerance": rel_diff is not None and rel_diff <= tolerance,
        "tolerance": tolerance,
        "reason": "ok",
    }
