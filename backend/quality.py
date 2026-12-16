"""
quality.py - market-data quality flags (M2c-3).

Every flag is computed from the current poll plus configuration thresholds.
No price, spread, or floor is hard-coded: all thresholds come from
``Settings.spread_wide`` and ``Settings.price_flooor``.

Flags per option leg:
  no_book      no bid or ask quoted
  wide_spread  relative spread (ask-bid)/mid exceeds SPREAD_WIDE
  near_floor   price used is at or below PRICE_FLOOR
  price_not_mid premium fed to the IV solver is not the mid price
  no_price     no last / bid / ask price at all

IV quality:
  ok     iv was computed and no quality flag is active
  low    iv was computed but one of wide_spread / near_floor / price_not_mid is active
  none   iv could not be computed (missing price, spot, or time)

``last_unchanged_seconds`` is computed in ``service.py`` by tracking per-contract
price history across polls, because it is stateful across polls.

All thresholds (SPREAD_WIDE, PRICE_FLOOR) come from config.py; no hard-coded
constants in this module.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

IVQuality = Literal["ok", "low", "none"]


@dataclass(frozen=True)
class QualityFlags:
    no_book: bool
    wide_spread: bool
    near_floor: bool
    price_not_mid: bool
    no_price: bool
    iv_quality: IVQuality


def compute_flags(
    *,
    bid: float | None,
    ask: float | None,
    last: float | None,
    price_used: float | None,
    price_source: str | None,
    iv: float | None,
    spread_rel: float | None,
    spread_wide: float,
    price_floor: float,
) -> QualityFlags:
    """Return quality flags for one option leg (pure, stateless)."""
    no_book = bid is None or ask is None

    wide_spread = False
    if spread_rel is not None and spread_wide > 0:
        wide_spread = spread_rel > spread_wide

    near_floor = False
    if price_used is not None and price_floor > 0:
        near_floor = price_used <= price_floor

    price_not_mid = price_source != "mid"

    no_price = last is None and bid is None and ask is None

    if iv is None:
        iv_quality: IVQuality = "none"
    elif wide_spread or near_floor or price_not_mid:
        iv_quality = "low"
    else:
        iv_quality = "ok"

    return QualityFlags(
        no_book=no_book,
        wide_spread=wide_spread,
        near_floor=near_floor,
        price_not_mid=price_not_mid,
        no_price=no_price,
        iv_quality=iv_quality,
    )


def flags_to_dict(flags: QualityFlags, last_unchanged_seconds: float | None = None) -> dict[str, object]:
    """Serialise flags plus the stateful last_unchanged_seconds into a plain dict."""
    return {
        "no_book": flags.no_book,
        "wide_spread": flags.wide_spread,
        "near_floor": flags.near_floor,
        "price_not_mid": flags.price_not_mid,
        "last_unchanged_seconds": last_unchanged_seconds,
        "no_price": flags.no_price,
        "iv_quality": flags.iv_quality,
    }
