"""
M2c-1 - relative bid/ask spread.

spread_rel = (ask - bid) / mid, as a fraction (1.18 means 118 %). The measurement helper has
no threshold; IV eligibility applies the separately configured IV_MAX_SPREAD cap. Quotes in the
regression cases are derived from real TSETMC rows or explicit edge values in the roadmap.
"""
import json
import os
import subprocess
import sys
from datetime import date, datetime
from pathlib import Path

import pytest

from chain_builder import PricingParams, _leg_payload, build_market, relative_spread
from config import Settings
from schemas import OptionLeg
from tsetmc_collector import TEHRAN_TZ, OptionQuote, parse_market_watch

PARAMS = PricingParams(risk_free_rate=0.30)
TODAY = date(2026, 12, 20)
FIXTURE = Path(__file__).parent / "fixtures" / "tsetmc_rows_20261220.json"


def make_quote(**overrides) -> OptionQuote:
    fields = dict(
        ins_code="C1", symbol="ضهرم8032", name="x", option_type="call", underlying_code="UA1",
        strike=68000.0, expiry=date(2026, 11, 18), contract_size=1000,
        last=None, close=None, yesterday=None, bid=None, ask=None,
        bid_volume=None, ask_volume=None, volume=0, value=None, trades=None,
        open_interest=None, prev_open_interest=None,
    )
    fields.update(overrides)
    return OptionQuote(**fields)


def payload_of(quote: OptionQuote, params: PricingParams = PARAMS, spot: float = 68500.0, years: float = 26 / 365) -> dict:
    return _leg_payload(quote, spot, years, quote.strike, params)


# -- relative_spread ------------------------------------------------------------------
@pytest.mark.parametrize(
    "bid,ask,expected",
    [
        (77, 300, 1.1830),        # put 38000: a spread wider than the price itself
        (8661, 8797, 0.0156),     # call 68000: a tight book
        (10671, 11582, 0.0819),   # put 80000
    ],
)
def test_relative_spread_matches_real_quotes(bid, ask, expected):
    assert relative_spread(bid, ask) == pytest.approx(expected, abs=1e-4)


@pytest.mark.parametrize("bid,ask", [(None, 70), (5, None), (0, 70), (5, 0), (70, 5)])
def test_relative_spread_is_none_without_a_valid_two_sided_book(bid, ask):
    assert relative_spread(bid, ask) is None


def test_locked_book_has_zero_spread():
    assert relative_spread(100, 100) == 0.0


# -- payload ----------------------------------------------------------------------------
def test_payload_carries_the_spread_of_the_book_even_without_trades():
    payload = payload_of(make_quote(bid=5.0, ask=70.0, last=35.0, close=93.0, yesterday=93.0, volume=0))
    assert payload["traded"] is False
    assert payload["spread_rel"] == pytest.approx(65 / 37.5, abs=1e-4)


def test_payload_spread_is_none_for_a_one_sided_book():
    payload = payload_of(make_quote(bid=351.0, ask=None, volume=0))
    assert payload["spread_rel"] is None


def test_payload_with_spread_matches_the_response_schema():
    payload = payload_of(make_quote(bid=8661.0, ask=8797.0, last=8711.0, close=8490.0, volume=119994))
    assert set(payload) == set(OptionLeg.model_fields)
    OptionLeg.model_validate(payload)


def test_iv_max_spread_has_provisional_configured_default():
    env = os.environ.copy()
    env["IV_MAX_SPREAD"] = ""
    result = subprocess.run(
        [sys.executable, "-c", "from config import settings; print(settings.iv_max_spread)"],
        cwd=Path(__file__).resolve().parents[1], env=env, capture_output=True, text=True, check=True,
    )
    assert result.stdout.strip() == "0.5"
    assert PARAMS.iv_max_spread == pytest.approx(Settings().iv_max_spread)


def test_iv_max_spread_can_be_set_by_environment():
    env = os.environ.copy()
    env["IV_MAX_SPREAD"] = "0.25"
    result = subprocess.run(
        [sys.executable, "-c", "from config import settings; print(settings.iv_max_spread)"],
        cwd=Path(__file__).resolve().parents[1], env=env, capture_output=True, text=True, check=True,
    )
    assert result.stdout.strip() == "0.25"


def test_roadmap_wide_quote_bid_1_ask_299_is_rejected_for_iv():
    """Roadmap edge case: synthetic call at the stated bid/ask; not a quote from the sample."""
    quote = make_quote(strike=130000.0, bid=1.0, ask=299.0)
    payload = payload_of(
        quote,
        PricingParams(risk_free_rate=0.30, iv_max_spread=0.50),
        spot=130000.0,
        years=30 / 365,
    )
    assert payload["spread_rel"] == pytest.approx(round(298 / 150, 4))
    assert payload["price_used"] is None
    assert payload["price_source"] is None
    assert payload["iv"] is None
    assert payload["quality"]["wide_spread"] is True


def test_roadmap_valid_quote_bid_130834_ask_135000_uses_mid():
    """Roadmap edge case: mid is below the 50% cap and remains the IV premium."""
    quote = make_quote(strike=130000.0, bid=130834.0, ask=135000.0)
    payload = payload_of(
        quote,
        PricingParams(risk_free_rate=0.30, iv_max_spread=0.50),
        spot=135000.0,
        years=365 / 365,
    )
    assert payload["spread_rel"] == pytest.approx(round((135000 - 130834) / ((135000 + 130834) / 2), 4))
    assert payload["price_used"] == pytest.approx((130834 + 135000) / 2)
    assert payload["price_source"] == "mid"
    assert payload["iv"] is not None


def test_real_faraz_wide_untraded_book_is_rejected_for_iv():
    """Real Faraz contracts at strike 330000, expiry 2027-04-18, from TSETMC on 2026-12-20."""
    payload = json.loads(FIXTURE.read_text(encoding="utf-8"))
    fetched_at = datetime(2026, 12, 20, 20, 34, 28, tzinfo=TEHRAN_TZ)
    snapshot = parse_market_watch(payload, fetched_at=fetched_at, today=TODAY)
    params = PricingParams(risk_free_rate=0.30, iv_max_spread=0.50)
    built = build_market(snapshot, params, TODAY)
    chain = built.chains[("8175784894140974", "2027-04-18")]
    assert chain["params"]["iv_max_spread"] == pytest.approx(0.50)
    row = next(item for item in chain["rows"] if item["strike"] == 330000)
    for side in ("call", "put"):
        leg = row[side]
        assert leg["volume"] == 0
        assert leg["bid"] == 1.0 and leg["ask"] is not None and leg["ask"] >= 299.0
        assert leg["spread_rel"] > 0.50
        assert leg["price_used"] is None and leg["iv"] is None
        assert leg["quality"]["wide_spread"] is True
