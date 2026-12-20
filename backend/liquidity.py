"""
liquidity.py - liquidity analytics for the option chain (M4).

Reads the built chain payload (the same structure cached by MarketService and served
by /api/option-chain) and returns aggregate liquidity metrics. All thresholds come
from Settings (liq_min_volume / liq_max_spread); nothing is hard-coded.
"""
from __future__ import annotations

from typing import Any

from config import settings


def compute_liquidity_metrics(
    chains: dict[str, Any],
    *,
    liq_min_volume: int | None = None,
    liq_max_spread: float,
) -> dict[str, Any]:
    """
    Aggregate liquidity metrics across all chains.

    liq_min_volume defaults to Settings.liq_min_volume (default 1).

    Returns a JSON-serialisable dict:
      total_volume, total_open_interest, total_trades, total_depth,
      avg_spread_rel, traded_contracts, total_contracts, traded_ratio,
      liquid_contracts, tight_spread_contracts
    """
    if liq_min_volume is None:
        liq_min_volume = settings.liq_min_volume

    total_volume = 0
    total_open_interest = 0
    total_trades = 0
    total_depth = 0
    spread_sum = 0.0
    spread_count = 0
    traded_contracts = 0
    total_contracts = 0
    liquid_contracts = 0
    tight_spread_contracts = 0

    for _key, payload in chains.items():
        if not isinstance(payload, dict) or "rows" not in payload:
            continue
        rows = payload.get("rows") or []
        for row in rows:
            for side in ("call", "put"):
                leg = row.get(side)
                if leg is None:
                    continue
                total_contracts += 1

                volume = leg.get("volume") or 0
                oi = leg.get("open_interest") or 0
                trades = leg.get("trades") or 0
                bid_vol = leg.get("bid_volume") or 0
                ask_vol = leg.get("ask_volume") or 0
                spread = leg.get("spread_rel")

                total_volume += volume
                total_open_interest += oi
                total_trades += trades
                total_depth += bid_vol + ask_vol

                if volume >= liq_min_volume:
                    liquid_contracts += 1

                if spread is not None:
                    spread_sum += spread
                    spread_count += 1
                    if spread <= liq_max_spread:
                        tight_spread_contracts += 1

                if leg.get("traded"):
                    traded_contracts += 1

    avg_spread_rel = round(spread_sum / spread_count, 4) if spread_count else None
    traded_ratio = round(traded_contracts / total_contracts, 4) if total_contracts else 0.0

    return {
        "total_volume": total_volume,
        "total_open_interest": total_open_interest,
        "total_trades": total_trades,
        "total_depth": total_depth,
        "avg_spread_rel": avg_spread_rel,
        "traded_contracts": traded_contracts,
        "total_contracts": total_contracts,
        "traded_ratio": traded_ratio,
        "liquid_contracts": liquid_contracts,
        "tight_spread_contracts": tight_spread_contracts,
    }
