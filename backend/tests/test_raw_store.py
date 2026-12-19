"""
tests/test_raw_store.py - offline tests for the M3b raw feed archive.

All tests use a temporary root so nothing is written to the repository.
"""
from __future__ import annotations

import gzip
import hashlib
import json
import os
from datetime import datetime, timedelta, timezone

import pytest

from raw_store import RawStore

PAYLOAD = {
    "instrumentOptMarketWatch": [
        {"insCode_C": "1", "lVal18AFC_C": "ضاهرم1", "strikePrice": 1000},
        {"insCode_P": "2", "lVal18AFC_P": "طاهرم1", "strikePrice": 1000},
    ]
}
DIFFERENT_PAYLOAD = {
    "instrumentOptMarketWatch": [
        {"insCode_C": "1", "lVal18AFC_C": "ضاهرم1", "strikePrice": 2000},
    ]
}
FETCHED = datetime.now(timezone.utc)


def _fresh(tmp_path, **kwargs):
    return RawStore(source="demo", root=str(tmp_path), **kwargs)


def test_stores_first_poll_and_skips_unchanged(tmp_path):
    store = _fresh(tmp_path, min_interval=0)
    r1 = store.maybe_store(PAYLOAD, FETCHED, changed=True)
    assert r1["stored"] is True
    assert r1["path"].endswith(".json.gz")
    assert os.path.exists(r1["path"])

    r2 = store.maybe_store(PAYLOAD, FETCHED, changed=False)
    assert r2["stored"] is False
    assert r2["reason"] == "unchanged"


def test_respects_min_interval(tmp_path):
    store = _fresh(tmp_path, min_interval=60)
    r1 = store.maybe_store(PAYLOAD, FETCHED, changed=True)
    assert r1["stored"] is True

    # 30 seconds later -> still within the interval -> rejected
    r2 = store.maybe_store(
        DIFFERENT_PAYLOAD, FETCHED + timedelta(seconds=30), changed=True
    )
    assert r2["stored"] is False
    assert r2["reason"] == "min_interval"

    # 70 seconds later -> past the interval -> stored again
    r3 = store.maybe_store(
        DIFFERENT_PAYLOAD, FETCHED + timedelta(seconds=70), changed=True
    )
    assert r3["stored"] is True


def test_atomic_temp_and_rename(tmp_path):
    store = _fresh(tmp_path, min_interval=0)
    store.maybe_store(PAYLOAD, FETCHED, changed=True)

    # no temporary files may be left behind
    leftovers = [
        p for p in tmp_path.rglob("*") if p.name.startswith(".") or ".tmp-" in p.name
    ]
    assert leftovers == [], leftovers

    gz_files = [p for p in tmp_path.rglob("*.json.gz")]
    assert len(gz_files) == 1


def test_index_jsonl_and_sha256(tmp_path):
    store = _fresh(tmp_path, min_interval=0)
    result = store.maybe_store(PAYLOAD, FETCHED, changed=True)
    assert result["stored"] is True

    day = FETCHED.strftime("%Y-%m-%d")
    index_path = tmp_path / "demo" / day / "index.jsonl"
    assert index_path.exists()
    line = index_path.read_text(encoding="utf-8").strip()
    record = json.loads(line)

    for key in ("fetched_at", "source", "sha256", "rows", "size", "file"):
        assert key in record, key
    assert record["source"] == "demo"
    assert record["rows"] == 2
    assert record["size"] > 0
    assert record["file"] == os.path.basename(result["path"])

    # the stored gzip decompresses to the original payload and its sha256 matches
    gz_path = tmp_path / "demo" / day / record["file"]
    with gzip.open(gz_path, "rb") as fh:
        decompressed = json.loads(fh.read().decode("utf-8"))
    assert decompressed == PAYLOAD
    assert hashlib.sha256(gz_path.read_bytes()).hexdigest() == record["sha256"]


def test_daily_quota_stops_storing_without_deleting(tmp_path):
    # quota of zero bytes -> nothing can ever be stored
    store = _fresh(tmp_path, min_interval=0, max_mb_per_day=0.0)
    r1 = store.maybe_store(PAYLOAD, FETCHED, changed=True)
    assert r1["stored"] is False
    assert r1["reason"] == "daily_quota"

    gz_files = [p for p in tmp_path.rglob("*.json.gz")]
    assert gz_files == []

    # quota that fits exactly one file: a second poll is rejected, nothing deleted
    store2 = _fresh(tmp_path, min_interval=0, max_mb_per_day=0.01)
    r_a = store2.maybe_store(PAYLOAD, FETCHED, changed=True)
    assert r_a["stored"] is True

    store2._daily_bytes = store2.max_mb_per_day * 1_000_000  # day is full
    r_b = store2.maybe_store(DIFFERENT_PAYLOAD, FETCHED, changed=True)
    assert r_b["stored"] is False
    assert r_b["reason"] == "daily_quota"

    gz_files = [p for p in tmp_path.rglob("*.json.gz")]
    assert len(gz_files) == 1  # no auto-delete


def test_demo_and_live_are_isolated(tmp_path):
    demo = _fresh(tmp_path)
    live = RawStore(source="live", root=str(tmp_path), min_interval=0)

    demo.maybe_store(PAYLOAD, FETCHED, changed=True)
    live.maybe_store(PAYLOAD, FETCHED, changed=True)

    demo_files = [p for p in tmp_path.rglob("*.json.gz") if "demo" in p.parts]
    live_files = [p for p in tmp_path.rglob("*.json.gz") if "live" in p.parts]
    assert len(demo_files) == 1
    assert len(live_files) == 1


def test_no_overwrite_on_same_name(tmp_path):
    # دو poll با fetched_at یکسان -> نام فایل یکسان -> دومین فایل پسوند یکتا می‌گیرد
    store = _fresh(tmp_path, min_interval=0)
    r1 = store.maybe_store(PAYLOAD, FETCHED, changed=True)
    assert r1["stored"] is True
    first_path = r1["path"]

    # همان fetched_at دوباره -> همچنان changed است اما نام فایل قبلی تکراری است
    r2 = store.maybe_store(DIFFERENT_PAYLOAD, FETCHED, changed=True)
    assert r2["stored"] is True
    assert r2["path"] != first_path
    assert os.path.exists(first_path)  # فایل اول حذف نشده است
    assert os.path.exists(r2["path"])  # فایل دوم جدید است

    gz_files = [p for p in tmp_path.rglob("*.json.gz")]
    assert len(gz_files) == 2


def test_status_shape(tmp_path):
    store = _fresh(tmp_path, min_interval=0)
    store.maybe_store(PAYLOAD, FETCHED, changed=True)
    st = store.status()

    for key in (
        "enabled", "root", "source", "day", "stored_today",
        "bytes_today", "max_mb_per_day", "min_interval_seconds", "quota_remaining_mb",
    ):
        assert key in st, key
    assert st["enabled"] is True
    assert st["source"] == "demo"
    assert st["stored_today"] == 1
    assert st["bytes_today"] > 0
    assert st["max_mb_per_day"] == 100.0


def test_unknown_paths_are_ignored_in_daily_bytes(tmp_path):
    store = _fresh(tmp_path)
    # drop an unrelated file into the day folder
    day_dir = tmp_path / "demo" / FETCHED.strftime("%Y-%m-%d")
    day_dir.mkdir(parents=True, exist_ok=True)
    (day_dir / "unrelated.txt").write_text("ignore me", encoding="utf-8")
    st = store.status()
    assert st["stored_today"] == 0
    assert st["bytes_today"] == 0
