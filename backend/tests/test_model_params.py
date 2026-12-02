"""
tests/test_model_params.py - offline tests for M3c (history audit / model params).

All tests use in-memory or temporary SQLite so the user's real database is never touched.
"""
from __future__ import annotations

import sqlite3
from datetime import date, datetime, timezone

import pytest
from sqlalchemy import inspect as sa_inspect, select
from sqlalchemy.orm import Session

from database import Database, Meta, ModelParams, Quote, SCHEMA_VERSION, SourceMismatchError


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _v1_database(tmp_path):
    """
    Build a database that looks exactly like a pre-M3c legacy database:
    contracts + quotes + meta with source='live' and schema_version='1',
    plus a few legacy quote rows.
    Returns the SQLAlchemy URL.
    """
    db_path = tmp_path / "legacy_v1.db"
    url = f"sqlite:///{db_path}"
    conn = sqlite3.connect(str(db_path))
    conn.execute(
        """
        CREATE TABLE contracts (
            ins_code VARCHAR(64) PRIMARY KEY,
            symbol VARCHAR(64),
            name VARCHAR(128) DEFAULT '',
            option_type VARCHAR(4),
            underlying_code VARCHAR(64),
            underlying_symbol VARCHAR(64),
            strike FLOAT,
            expiry DATE,
            contract_size INTEGER DEFAULT 1000
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE quotes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ins_code VARCHAR(64) REFERENCES contracts(ins_code),
            ts DATETIME,
            underlying_price FLOAT,
            last FLOAT,
            bid FLOAT,
            ask FLOAT,
            volume INTEGER,
            open_interest INTEGER,
            iv FLOAT,
            delta FLOAT
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE meta (
            key VARCHAR(64) PRIMARY KEY,
            value VARCHAR(255) NOT NULL
        )
        """
    )
    conn.execute(
        "INSERT INTO contracts VALUES ('101', 'سهم۱', 'سهام ۱', 'call', 'UA1', 'هامهٔ ۱', 1000.0, '2026-12-01', 1000)"
    )
    conn.execute(
        "INSERT INTO contracts VALUES ('102', 'سهم۲', 'سهام ۲', 'put', 'UA1', 'هامهٔ ۱', 1050.0, '2026-12-01', 1000)"
    )
    conn.execute(
        "INSERT INTO quotes (ins_code, ts, last, bid, ask, volume) VALUES ('101', '2026-11-25 10:00:00', 100.0, 99.0, 101.0, 500)"
    )
    conn.execute(
        "INSERT INTO quotes (ins_code, ts, last, bid, ask, volume) VALUES ('102', '2026-11-25 10:00:00', 50.0, 49.0, 51.0, 0)"
    )
    conn.execute("INSERT INTO meta VALUES ('source', 'live')")
    conn.execute("INSERT INTO meta VALUES ('schema_version', '1')")
    conn.commit()
    conn.close()
    return url


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

def test_schema_version_is_two():
    assert SCHEMA_VERSION == 2


def test_fresh_database_has_all_m3c_tables_and_columns(tmp_path):
    url = f"sqlite:///{tmp_path / 'fresh.db'}"
    db = Database(url)
    db.ensure_source("demo")

    inspector = sa_inspect(db.engine)
    quote_cols = {c["name"] for c in inspector.get_columns("quotes")}
    for col in ("price_source", "price_used", "traded", "spread_rel", "params_id"):
        assert col in quote_cols, col
    assert inspector.has_table("model_params")


def test_migration_v1_to_v2_adds_columns_and_keeps_legacy_null(tmp_path):
    url = _v1_database(tmp_path)

    # snapshot legacy rows before migration
    conn = sqlite3.connect(url.replace("sqlite:///", ""))
    legacy_count = conn.execute("SELECT count(*) FROM quotes").fetchone()[0]
    conn.close()

    db = Database(url)
    db.ensure_source("live")  # triggers migration v1 -> v2

    inspector = sa_inspect(db.engine)
    quote_cols = {c["name"] for c in inspector.get_columns("quotes")}
    for col in ("price_source", "price_used", "traded", "spread_rel", "params_id"):
        assert col in quote_cols, col
    assert inspector.has_table("model_params")

    # legacy rows still exist, params_id is NULL
    with Session(db.engine) as session:
        rows = session.execute(select(Quote)).scalars().all()
    assert len(rows) == legacy_count
    assert all(row.params_id is None for row in rows)
    assert db.get_meta("schema_version") == "2"


def test_migration_is_idempotent(tmp_path):
    url = _v1_database(tmp_path)
    db = Database(url)
    db.ensure_source("live")  # first migration
    db.ensure_source("live")  # second call: no-op, no error


def test_new_quotes_store_price_provenance(tmp_path):
    url = f"sqlite:///{tmp_path / 'new.db'}"
    db = Database(url)
    db.ensure_source("demo")

    ts = datetime(2026, 11, 25, 10, 0, 0, tzinfo=timezone.utc)
    written = db.save_snapshot(
        [
            {
                "ins_code": "101",
                "symbol": "سهم۱",
                "name": "سهام ۱",
                "option_type": "call",
                "underlying_code": "UA1",
                "underlying_symbol": "هامهٔ ۱",
                "strike": 1000.0,
                "expiry": date(2026, 12, 1),
                "contract_size": 1000,
                "underlying_price": 9800.0,
                "last": 100.0,
                "bid": 99.0,
                "ask": 101.0,
                "volume": 500,
                "open_interest": 2000,
                "iv": 0.45,
                "delta": 0.6,
                "price_source": "mid",
                "price_used": 100.0,
                "traded": True,
                "spread_rel": 0.02,
            }
        ],
        ts,
    )
    assert written == 1

    rows = db.history("101", limit=10)
    assert len(rows) == 1
    row = rows[0]
    assert row["price_source"] == "mid"
    assert row["price_used"] == 100.0
    assert row["traded"] is True
    assert row["spread_rel"] == 0.02
    assert row["params_id"] is None  # not attributed yet


def test_unknown_source_still_refused(tmp_path):
    url = f"sqlite:///{tmp_path / 'empty.db'}"
    db = Database(url)
    with pytest.raises(SourceMismatchError):
        db.ensure_source("mars")


def test_version_mismatch_still_refused(tmp_path):
    url = f"sqlite:///{tmp_path / 'v999.db'}"
    db = Database(url)
    db.create_schema()
    with Session(db.engine) as session, session.begin():
        session.merge(Meta(key="source", value="demo"))
        session.merge(Meta(key="schema_version", value="999"))
    db2 = Database(url)
    with pytest.raises(SourceMismatchError):
        db2.ensure_source("demo")


def test_model_params_can_be_inserted(tmp_path):
    url = f"sqlite:///{tmp_path / 'params.db'}"
    db = Database(url)
    db.ensure_source("demo")

    with Session(db.engine) as session, session.begin():
        session.add(
            ModelParams(
                label="baseline-202611",
                risk_free_rate=0.30,
                dividend_yield=0.0,
                day_count=365,
                iv_price_source="mid",
                underlying_price_source="last",
                atm_band=0.01,
            )
        )
    with Session(db.engine) as session:
        params = session.execute(select(ModelParams)).scalars().all()
    assert len(params) == 1
    assert params[0].label == "baseline-202611"
    assert params[0].risk_free_rate == 0.30
