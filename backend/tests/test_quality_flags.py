"""
tests/test_quality_flags.py - offline tests for M2c-3 (quality flags).

All thresholds come from config (spread_wide / price_floor); no literals in code.
"""
from __future__ import annotations

from datetime import datetime, timezone

from chain_builder import BuiltMarket
from database import Database
from quality import QualityFlags, compute_flags, flags_to_dict
from service import MarketService


def test_no_book_when_bid_or_ask_missing():
    flags = compute_flags(
        bid=None, ask=101.0, last=100.0, price_used=100.0, price_source="mid",
        iv=0.45, spread_rel=None, spread_wide=0.05, price_floor=100.0,
    )
    assert flags.no_book is True


def test_no_book_false_when_both_present():
    flags = compute_flags(
        bid=99.0, ask=101.0, last=100.0, price_used=100.0, price_source="mid",
        iv=0.45, spread_rel=0.02, spread_wide=0.05, price_floor=100.0,
    )
    assert flags.no_book is False


def test_wide_spread_when_above_threshold():
    flags = compute_flags(
        bid=99.0, ask=105.0, last=100.0, price_used=102.0, price_source="mid",
        iv=0.45, spread_rel=0.06, spread_wide=0.05, price_floor=100.0,
    )
    assert flags.wide_spread is True


def test_wide_spread_false_when_below_threshold():
    flags = compute_flags(
        bid=99.0, ask=100.4, last=100.0, price_used=100.0, price_source="mid",
        iv=0.45, spread_rel=0.04, spread_wide=0.05, price_floor=100.0,
    )
    assert flags.wide_spread is False


def test_near_floor_when_price_at_or_below_floor():
    flags = compute_flags(
        bid=99.0, ask=101.0, last=100.0, price_used=100.0, price_source="mid",
        iv=0.45, spread_rel=0.02, spread_wide=0.05, price_floor=100.0,
    )
    assert flags.near_floor is True

    flags2 = compute_flags(
        bid=99.0, ask=101.0, last=99.0, price_used=99.0, price_source="mid",
        iv=0.45, spread_rel=0.02, spread_wide=0.05, price_floor=100.0,
    )
    assert flags2.near_floor is True


def test_near_floor_false_when_above_floor():
    flags = compute_flags(
        bid=99.0, ask=101.0, last=150.0, price_used=150.0, price_source="mid",
        iv=0.45, spread_rel=0.02, spread_wide=0.05, price_floor=100.0,
    )
    assert flags.near_floor is False


def test_price_not_mid_when_source_is_last_or_close():
    flags_mid = compute_flags(
        bid=99.0, ask=101.0, last=100.0, price_used=100.0, price_source="mid",
        iv=0.45, spread_rel=0.02, spread_wide=0.05, price_floor=100.0,
    )
    assert flags_mid.price_not_mid is False

    flags_last = compute_flags(
        bid=99.0, ask=101.0, last=100.0, price_used=100.0, price_source="last",
        iv=0.45, spread_rel=0.02, spread_wide=0.05, price_floor=100.0,
    )
    assert flags_last.price_not_mid is True

    flags_none = compute_flags(
        bid=99.0, ask=101.0, last=100.0, price_used=100.0, price_source=None,
        iv=0.45, spread_rel=0.02, spread_wide=0.05, price_floor=100.0,
    )
    assert flags_none.price_not_mid is True


def test_no_price_when_all_none():
    flags = compute_flags(
        bid=None, ask=None, last=None, price_used=None, price_source=None,
        iv=None, spread_rel=None, spread_wide=0.05, price_floor=100.0,
    )
    assert flags.no_price is True
    assert flags.iv_quality == "none"


def test_no_price_false_when_any_price_present():
    flags = compute_flags(
        bid=99.0, ask=None, last=None, price_used=None, price_source=None,
        iv=None, spread_rel=None, spread_wide=0.05, price_floor=100.0,
    )
    assert flags.no_price is False


def test_iv_quality_ok_when_iv_present():
    flags = compute_flags(
        bid=99.0, ask=101.0, last=100.0, price_used=100.0, price_source="mid",
        iv=0.45, spread_rel=0.02, spread_wide=0.05, price_floor=100.0,
    )
    assert flags.iv_quality == "ok"


def test_flags_to_dict_includes_last_unchanged_seconds():
    flags = compute_flags(
        bid=99.0, ask=101.0, last=100.0, price_used=150.0, price_source="mid",
        iv=0.45, spread_rel=0.02, spread_wide=0.05, price_floor=100.0,
    )
    d = flags_to_dict(flags, last_unchanged_seconds=120.5)
    assert d["no_book"] is False
    assert d["wide_spread"] is False
    assert d["near_floor"] is False
    assert d["price_not_mid"] is False
    assert d["last_unchanged_seconds"] == 120.5
    assert d["no_price"] is False
    assert d["iv_quality"] == "ok"


def test_track_last_unchanged_records_seconds_when_unchanged():
    """service._track_last_unchanged records seconds when last price unchanged from previous poll."""
    fetched_at = datetime(2026, 11, 24, 10, 0, 0, tzinfo=timezone.utc)

    built = BuiltMarket(
        underlyings=[],
        chains={
            ("UA1", "2026-12-01"): {
                "underlying": {},
                "rows": [
                    {
                        "strike": 1000.0,
                        "call": {
                            "ins_code": "101",
                            "last": 100.0,
                            "quality": flags_to_dict(
                                compute_flags(
                                    bid=99.0, ask=101.0, last=100.0,
                                    price_used=100.0, price_source="mid",
                                    iv=0.45, spread_rel=0.02,
                                    spread_wide=0.05, price_floor=100.0,
                                ),
                                last_unchanged_seconds=None,
                            ),
                        },
                        "put": None,
                    }
                ],
            }
        },
        contracts=[],
    )

    service = object.__new__(MarketService)
    # previous poll: same last price, 60 seconds earlier
    service._last_state = {"101": (100.0, datetime(2026, 11, 24, 9, 59, 0, tzinfo=timezone.utc))}
    service._track_last_unchanged(built, fetched_at)

    call = built.chains[("UA1", "2026-12-01")]["rows"][0]["call"]
    assert call["quality"]["last_unchanged_seconds"] == 60.0


def test_track_last_unchanged_none_when_last_changed():
    built = BuiltMarket(
        underlyings=[],
        chains={
            ("UA1", "2026-12-01"): {
                "underlying": {},
                "rows": [
                    {
                        "strike": 1000.0,
                        "call": {
                            "ins_code": "101",
                            "last": 105.0,  # changed from previous 100.0
                            "quality": flags_to_dict(
                                compute_flags(
                                    bid=99.0, ask=101.0, last=105.0,
                                    price_used=105.0, price_source="mid",
                                    iv=0.45, spread_rel=0.02,
                                    spread_wide=0.05, price_floor=100.0,
                                ),
                                last_unchanged_seconds=None,
                            ),
                        },
                        "put": None,
                    }
                ],
            }
        },
        contracts=[],
    )

    service = object.__new__(MarketService)
    service._last_state = {"101": (100.0, datetime(2026, 11, 24, 9, 59, 0, tzinfo=timezone.utc))}
    service._track_last_unchanged(built, datetime(2026, 11, 24, 10, 0, 0, tzinfo=timezone.utc))

    call = built.chains[("UA1", "2026-12-01")]["rows"][0]["call"]
    assert call["quality"]["last_unchanged_seconds"] is None


def test_track_last_unchanged_none_when_no_previous_state():
    built = BuiltMarket(
        underlyings=[],
        chains={
            ("UA1", "2026-12-01"): {
                "underlying": {},
                "rows": [
                    {
                        "strike": 1000.0,
                        "call": {
                            "ins_code": "101",
                            "last": 100.0,
                            "quality": flags_to_dict(
                                compute_flags(
                                    bid=99.0, ask=101.0, last=100.0,
                                    price_used=100.0, price_source="mid",
                                    iv=0.45, spread_rel=0.02,
                                    spread_wide=0.05, price_floor=100.0,
                                ),
                                last_unchanged_seconds=None,
                            ),
                        },
                        "put": None,
                    }
                ],
            }
        },
        contracts=[],
    )

    service = object.__new__(MarketService)  # no previous state
    service._last_state = {}
    service._track_last_unchanged(built, datetime(2026, 11, 24, 10, 0, 0, tzinfo=timezone.utc))

    call = built.chains[("UA1", "2026-12-01")]["rows"][0]["call"]
    assert call["quality"]["last_unchanged_seconds"] is None



def test_iv_quality_low_when_iv_below_threshold():
    """iv_quality='low' when IV is below IV_LOW_THRESHOLD (موقت pending quality_report)."""
    from quality import IV_LOW_THRESHOLD

    flags = compute_flags(
        bid=99.0, ask=101.0, last=100.0, price_used=100.0, price_source="mid",
        iv=IV_LOW_THRESHOLD / 2, spread_rel=0.02, spread_wide=0.05, price_floor=100.0,
    )
    assert flags.iv_quality == "low"


def test_iv_quality_ok_when_iv_above_threshold():
    flags = compute_flags(
        bid=99.0, ask=101.0, last=100.0, price_used=100.0, price_source="mid",
        iv=0.50, spread_rel=0.02, spread_wide=0.05, price_floor=100.0,
    )
    assert flags.iv_quality == "ok"
