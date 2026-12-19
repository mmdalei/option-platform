"""
tests/reference_model.py - independent Black-Scholes reference model (R2).

Cross-checks ``backend/calculator.py`` using a completely different algorithm stack:
  * CDF:  numerical integration (composite trapezoidal rule) instead of math.erf
  * Greeks: finite differences (central difference) instead of analytical derivatives
  * IV:   bisection instead of Brent's method

No import from calculator.py. Pure Python standard library only (math).
No numpy, no scipy. Designed so any divergence between the two implementations
surfaces as a test failure.
"""
from __future__ import annotations

import math
from typing import Literal

OptionType = Literal["call", "put"]

# Tolerances for cross-checking against calculator.py (M2c-4 / R2).
PRICE_TOL = 1e-4          # absolute price tolerance (Rials)
IV_TOL = 1e-4             # absolute IV tolerance
GREEKS_TOL = 1e-3         # absolute Greeks tolerance


# ---------------------------------------------------------------------------
# Standard normal CDF via numerical integration (trapezoidal rule)
# ---------------------------------------------------------------------------

def _std_normal_pdf(x: float) -> float:
    """Standard normal density: exp(-x^2/2) / sqrt(2*pi)."""
    return math.exp(-0.5 * x * x) / math.sqrt(2.0 * math.pi)


def _std_normal_cdf(x: float, n_steps: int = 20000) -> float:
    """
    Standard normal CDF computed by integrating the PDF from -inf to x.

    Uses the composite trapezoidal rule on [-12, x] (12 sigma covers the
    left tail to machine precision for double floats).
    """
    if x <= -12.0:
        return 0.0
    if x >= 12.0:
        return 1.0

    a = -12.0
    b = x
    h = (b - a) / n_steps
    total = 0.5 * (_std_normal_pdf(a) + _std_normal_pdf(b))
    for i in range(1, n_steps):
        xi = a + i * h
        total += _std_normal_pdf(xi)
    return total * h


# ---------------------------------------------------------------------------
# Black-Scholes-Merton price (numerical CDF path)
# ---------------------------------------------------------------------------

def _d1_d2(S: float, K: float, T: float, r: float, sigma: float, q: float) -> tuple[float, float]:
    vol_sqrt_t = sigma * math.sqrt(T)
    d1 = (math.log(S / K) + (r - q + 0.5 * sigma * sigma) * T) / vol_sqrt_t
    return d1, d1 - vol_sqrt_t


def bs_price_ref(
    S: float,
    K: float,
    T: float,
    r: float,
    sigma: float,
    option_type: OptionType,
    q: float = 0.0,
) -> float:
    """
    Theoretical premium per share (Rials) via numerical CDF.

    Mirrors calculator.bs_price but replaces math.erf CDF with numerical
    integration so the two implementations are independent.
    """
    if option_type not in ("call", "put"):
        raise ValueError(f"option_type must be 'call' or 'put', got {option_type!r}")
    if T < 0.0:
        T = 0.0
    if sigma <= 0.0 or T == 0.0:
        disc_s = S * math.exp(-q * T)
        disc_k = K * math.exp(-r * T)
        if option_type == "call":
            return max(disc_s - disc_k, 0.0)
        return max(disc_k - disc_s, 0.0)

    d1, d2 = _d1_d2(S, K, T, r, sigma, q)
    disc_s = S * math.exp(-q * T)
    disc_k = K * math.exp(-r * T)
    if option_type == "call":
        return disc_s * _std_normal_cdf(d1) - disc_k * _std_normal_cdf(d2)
    return disc_k * _std_normal_cdf(-d2) - disc_s * _std_normal_cdf(-d1)


# ---------------------------------------------------------------------------
# Greeks via finite differences
# ---------------------------------------------------------------------------

def greeks_ref(
    S: float,
    K: float,
    T: float,
    r: float,
    sigma: float,
    option_type: OptionType,
    q: float = 0.0,
    day_count: int = 365,
) -> dict[str, float]:
    """
    Delta, Gamma, Theta, Vega via central finite differences.

    Mirrors calculator.greeks but uses finite differences instead of
    analytical derivatives, making it an independent implementation.
    """
    if option_type not in ("call", "put"):
        raise ValueError(f"option_type must be 'call' or 'put', got {option_type!r}")
    if T <= 0.0 or sigma <= 0.0:
        if option_type == "call":
            delta = 1.0 if S > K else 0.0
        else:
            delta = -1.0 if S < K else 0.0
        return {"delta": delta, "gamma": 0.0, "theta": 0.0, "vega": 0.0}

    # Delta and Gamma: central difference in S
    dS = max(S * 1e-4, 1e-6)
    price_up = bs_price_ref(S + dS, K, T, r, sigma, option_type, q)
    price_down = bs_price_ref(S - dS, K, T, r, sigma, option_type, q)
    price_mid = bs_price_ref(S, K, T, r, sigma, option_type, q)
    delta = (price_up - price_down) / (2.0 * dS)
    gamma = (price_up - 2.0 * price_mid + price_down) / (dS * dS)

    # Vega: central difference in sigma
    dSig = max(sigma * 1e-4, 1e-6)
    vega_up = bs_price_ref(S, K, T, r, sigma + dSig, option_type, q)
    vega_down = bs_price_ref(S, K, T, r, sigma - dSig, option_type, q)
    vega = (vega_up - vega_down) / (2.0 * dSig) / 100.0  # per 1 vol point

    # Theta: -dV/dT (time moving forward reduces T); central difference in T
    dT = 1.0 / day_count
    theta_up = bs_price_ref(S, K, T + dT, r, sigma, option_type, q)
    theta_down = bs_price_ref(S, K, T - dT, r, sigma, option_type, q)
    theta = -(theta_up - theta_down) / (2.0 * dT) / day_count

    return {"delta": delta, "gamma": gamma, "theta": theta, "vega": vega}


# ---------------------------------------------------------------------------
# Implied volatility via bisection
# ---------------------------------------------------------------------------

IV_MIN = 1e-4   # 0.01%
IV_MAX = 5.0    # 500%


def implied_volatility_ref(
    price: float,
    S: float,
    K: float,
    T: float,
    r: float,
    option_type: OptionType,
    q: float = 0.0,
    tol: float = 1e-8,
    max_iter: int = 200,
) -> float | None:
    """
    Implied volatility via bisection on [IV_MIN, IV_MAX].

    Mirrors calculator.implied_volatility but uses bisection instead of Brent's
    method, making it an independent implementation.
    """
    if option_type not in ("call", "put"):
        raise ValueError(f"option_type must be 'call' or 'put', got {option_type!r}")
    if not all(math.isfinite(v) for v in (price, S, K, T, r, q)):
        return None
    if price <= 0.0 or S <= 0.0 or K <= 0.0 or T <= 0.0:
        return None

    disc_s = S * math.exp(-q * T)
    disc_k = K * math.exp(-r * T)
    if option_type == "call":
        lower, upper = max(disc_s - disc_k, 0.0), disc_s
    else:
        lower, upper = max(disc_k - disc_s, 0.0), disc_k
    if price <= lower or price >= upper:
        return None

    def objective(sigma: float) -> float:
        return bs_price_ref(S, K, T, r, sigma, option_type, q) - price

    f_lo = objective(IV_MIN)
    f_hi = objective(IV_MAX)
    if f_lo > 0.0 or f_hi < 0.0:
        return None

    lo, hi = IV_MIN, IV_MAX
    for _ in range(max_iter):
        mid = 0.5 * (lo + hi)
        f_mid = objective(mid)
        if abs(f_mid) < tol:
            return mid
        if f_lo * f_mid <= 0.0:
            hi = mid
            f_hi = f_mid
        else:
            lo = mid
            f_lo = f_mid
    return 0.5 * (lo + hi)
