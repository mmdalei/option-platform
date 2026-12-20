"""Read-only price-basis audit rules and the small real 2026-12-20 sample."""
import json
from datetime import date, datetime
from pathlib import Path
from types import SimpleNamespace

import pytest

from tools.audit.compare_iv_price_bases import BASES, basis_price, compare_snapshot
from tsetmc_collector import TEHRAN_TZ, parse_market_watch

FIXTURE = Path(__file__).parent / "fixtures" / "tsetmc_rows_20261220.json"
TODAY = date(2026, 12, 20)
FETCHED_AT = datetime(2026, 12, 20, 20, 34, 28, tzinfo=TEHRAN_TZ)


def test_price_bases_are_explicit_and_do_not_fall_back():
    traded = SimpleNamespace(bid=100.0, ask=120.0, last=111.0, volume=4)
    untraded = SimpleNamespace(bid=100.0, ask=120.0, last=115.0, volume=0)
    missing_ask = SimpleNamespace(bid=100.0, ask=None, last=111.0, volume=0)

    assert basis_price(traded, "mid") == 110.0
    assert basis_price(traded, "last-if-traded-else-ask") == 111.0
    assert basis_price(traded, "ask") == 120.0
    assert basis_price(untraded, "last-if-traded-else-ask") == 120.0
    assert basis_price(missing_ask, "last-if-traded-else-ask") is None
    assert basis_price(SimpleNamespace(bid=120.0, ask=100.0, last=111.0, volume=1), "mid") is None


def test_real_ahrom_sample_is_audited_by_trade_state_and_expiry():
    """Real Ahrom contracts ضهرم100000 and ضهرم130000 from TSETMC, 2026-12-20."""
    payload = json.loads(FIXTURE.read_text(encoding="utf-8"))
    snapshot = parse_market_watch(payload, fetched_at=FETCHED_AT, today=TODAY)
    assert len(snapshot.options) == 10

    reports = {
        basis: compare_snapshot(snapshot, TODAY)
        for basis in BASES
    }
    totals = {
        basis: sum(row["iv_legs"] for row in rows if row["basis"] == basis)
        for basis, rows in reports.items()
    }
    assert totals == {"mid": 4, "last-if-traded-else-ask": 6, "ask": 4}

    last_report = [
        row for row in reports["last-if-traded-else-ask"]
        if row["basis"] == "last-if-traded-else-ask"
    ]
    ahrom_jan = next(
        row for row in last_report
        if row["underlying"] == "اهرم" and row["expiry"] == "2027-01-20" and row["trade_state"] == "traded"
    )
    assert ahrom_jan["iv_legs"] == 2
    assert ahrom_jan["paired_strikes"] == 1
    assert ahrom_jan["call_minus_put_iv_pp"] == pytest.approx(54.11, abs=0.01)


def test_real_faraz_untraded_wide_book_is_present_for_guard_validation():
    """Real Faraz call/put contracts at strike 330000, 2027-04-18, sampled 2026-12-20."""
    payload = json.loads(FIXTURE.read_text(encoding="utf-8"))
    snapshot = parse_market_watch(payload, fetched_at=FETCHED_AT, today=TODAY)
    quotes = [q for q in snapshot.options if q.underlying_code == "8175784894140974" and q.strike == 330000]
    assert len(quotes) == 2
    assert all(q.volume == 0 and q.bid == 1 for q in quotes)
    assert all(q.ask >= 299 for q in quotes)
    assert all(q.ask > q.bid for q in quotes)

    real_wide = next(
        row for row in compare_snapshot(snapshot, TODAY)
        if row["basis"] == "mid" and row["underlying"] == "فزر"
        and row["expiry"] == "2027-04-18" and row["trade_state"] == "untraded"
    )
    assert real_wide["iv_legs"] == 2
