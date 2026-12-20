"""Read-only IV comparison across three explicit option-price bases.

Usage (from backend/):
    python tools/audit/compare_iv_price_bases.py samples/tsetmc_raw_YYYYMMDDTHHMMSSZ.json --as-of YYYY-MM-DD

This script does not write to the database or change any pricing defaults.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from datetime import date, datetime
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

BACKEND = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(BACKEND))

from calculator import implied_volatility, year_fraction  # noqa: E402
from chain_builder import pick_underlying_price  # noqa: E402
from config import settings  # noqa: E402
from tsetmc_collector import TEHRAN_TZ, parse_market_watch  # noqa: E402

BASES = ("mid", "last-if-traded-else-ask", "ask")


def basis_price(quote, basis: str) -> float | None:
    """Return exactly the requested premium source; do not silently fall back."""
    if basis == "mid":
        if quote.bid is None or quote.ask is None or quote.ask < quote.bid:
            return None
        return (quote.bid + quote.ask) / 2.0
    if basis == "last-if-traded-else-ask":
        return quote.last if quote.volume > 0 else quote.ask
    if basis == "ask":
        return quote.ask
    raise ValueError(f"unknown price basis: {basis}")


def compare_snapshot(snapshot, today: date) -> list[dict]:
    """Calculate leg counts and matched-strike call-minus-put IV gaps by basis."""
    rows: list[dict] = []
    symbols = {code: item.symbol for code, item in snapshot.underlyings.items()}
    for basis in BASES:
        groups: dict[tuple[str, date, bool], dict] = defaultdict(
            lambda: {"legs": 0, "iv_legs": 0, "calls": 0, "puts": 0, "pairs": []}
        )
        by_pair: dict[tuple[str, date, float, bool], dict[str, float]] = defaultdict(dict)
        for quote in snapshot.options:
            if quote.expiry < today:
                continue
            traded = quote.volume > 0
            key = (quote.underlying_code, quote.expiry, traded)
            group = groups[key]
            group["legs"] += 1
            price = basis_price(quote, basis)
            spot = pick_underlying_price(snapshot.underlyings[quote.underlying_code], settings.underlying_price_source)
            years = year_fraction(quote.expiry, today, settings.day_count)
            iv = None
            if price is not None and spot is not None and years > 0:
                iv = implied_volatility(
                    price, spot, quote.strike, years, settings.risk_free_rate,
                    quote.option_type, settings.dividend_yield,
                )
            if iv is not None:
                group["iv_legs"] += 1
                group["calls" if quote.option_type == "call" else "puts"] += 1
                by_pair[(quote.underlying_code, quote.expiry, quote.strike, traded)][quote.option_type] = iv

        for (underlying, expiry, traded), group in groups.items():
            pair_ivs = [
                pair["call"] - pair["put"]
                for (code, exp, _strike, pair_traded), pair in by_pair.items()
                if code == underlying and exp == expiry and pair_traded == traded
                and "call" in pair and "put" in pair
            ]
            gap = (sum(pair_ivs) / len(pair_ivs) * 100.0) if pair_ivs else None
            rows.append({
                "basis": basis,
                "underlying": symbols.get(underlying, underlying),
                "expiry": expiry.isoformat(),
                "trade_state": "traded" if traded else "untraded",
                "legs": group["legs"],
                "iv_legs": group["iv_legs"],
                "calls_iv": group["calls"],
                "puts_iv": group["puts"],
                "paired_strikes": len(pair_ivs),
                "call_minus_put_iv_pp": gap,
            })
    return sorted(rows, key=lambda row: (row["underlying"], row["expiry"], row["trade_state"], BASES.index(row["basis"])))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("raw_json", type=Path, help="unchanged probe output JSON")
    parser.add_argument("--as-of", required=True, type=date.fromisoformat, help="Tehran market date of the sample (YYYY-MM-DD)")
    args = parser.parse_args()
    try:
        payload = json.loads(args.raw_json.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        parser.error(f"cannot read raw JSON: {exc}")
    fetched_at = datetime.combine(args.as_of, datetime.min.time(), tzinfo=TEHRAN_TZ)
    snapshot = parse_market_watch(payload, fetched_at=fetched_at, today=args.as_of)
    results = compare_snapshot(snapshot, args.as_of)
    print(f"sample: {args.raw_json.name}; as-of: {args.as_of}; parsed legs: {len(snapshot.options)}")
    print(f"assumptions: r={settings.risk_free_rate:.4f}; q={settings.dividend_yield:.4f}; day_count={settings.day_count}; spot={settings.underlying_price_source}")
    print("basis\tunderlying\texpiry\ttrade_state\tlegs\tIV legs\tcall IV\tput IV\tpaired strikes\tmean call-put IV (pp)")
    for row in results:
        gap = "—" if row["call_minus_put_iv_pp"] is None else f"{row['call_minus_put_iv_pp']:+.2f}"
        print(
            f"{row['basis']}\t{row['underlying']}\t{row['expiry']}\t{row['trade_state']}\t"
            f"{row['legs']}\t{row['iv_legs']}\t{row['calls_iv']}\t{row['puts_iv']}\t"
            f"{row['paired_strikes']}\t{gap}"
        )
    for basis in BASES:
        subset = [row for row in results if row["basis"] == basis]
        print(f"TOTAL {basis}: {sum(r['legs'] for r in subset)} legs; {sum(r['iv_legs'] for r in subset)} IVs")
        for state in ("traded", "untraded"):
            state_rows = [row for row in subset if row["trade_state"] == state]
            paired = sum(row["paired_strikes"] for row in state_rows)
            gap_sum = sum(
                row["call_minus_put_iv_pp"] * row["paired_strikes"]
                for row in state_rows if row["call_minus_put_iv_pp"] is not None
            )
            gap = gap_sum / paired if paired else None
            gap_text = "—" if gap is None else f"{gap:+.2f} pp"
            print(
                f"  {state}: {sum(r['legs'] for r in state_rows)} legs; "
                f"{sum(r['iv_legs'] for r in state_rows)} IVs "
                f"(calls {sum(r['calls_iv'] for r in state_rows)}, puts {sum(r['puts_iv'] for r in state_rows)}); "
                f"{paired} paired strikes; weighted call-put gap {gap_text}"
            )
    print("note: call-put gap is the average matched-strike call IV minus put IV, in percentage points; no defaults changed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
