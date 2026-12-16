"""
tests/test_replay.py - offline tests for M6 (replay / no-lookahead).
"""
from __future__ import annotations

from datetime import datetime, timedelta

from replay import MarketTick, ReplayCollector, ReplayEngine, assert_no_lookahead


def _tick(i: int) -> MarketTick:
    return MarketTick(
        ts=datetime(2026, 11, 25, 10, 0, i),
        spot=100.0 + i,
        call_price=float(i),
        put_price=None,
    )


def test_play_runs_decide_for_every_tick():
    ticks = [_tick(i) for i in range(5)]
    engine = ReplayEngine(ticks)
    calls: list[tuple[int, int]] = []

    def decide(history, current):
        calls.append((len(history), current.ts.minute * 60 + current.ts.second))
        return len(history)

    decisions = engine.play(decide)
    assert decisions == [0, 1, 2, 3, 4]
    # history length strictly increases: 0, 1, 2, 3, 4
    assert calls == [(0, 0), (1, 1), (2, 2), (3, 3), (4, 4)]


def test_no_lookahead_history_is_strict_past():
    ticks = [_tick(i) for i in range(4)]
    engine = ReplayEngine(ticks)
    seen_history_lengths: list[int] = []

    def decide(history, current):
        seen_history_lengths.append(len(history))
        return None

    engine.play(decide)
    assert seen_history_lengths == [0, 1, 2, 3]  # never includes current or future


def test_assert_no_lookahead_property():
    ticks = [_tick(i) for i in range(3)]
    engine = ReplayEngine(ticks)

    def decide(history, current):
        # A malicious decision function cannot reach future ticks through the
        # engine: history only contains ticks before current.
        assert len(history) <= ticks.index(current)
        return None

    assert_no_lookahead(engine, decide)


def test_empty_ticks():
    engine = ReplayEngine([])
    assert engine.play(lambda h, c: None) == []


def test_replay_collector_snapshot_at_from_fetched_at():
    """R6: snapshot_at derives from tick.ts (which comes from snapshot.fetched_at)."""
    ticks = [_tick(i) for i in range(3)]
    engine = ReplayEngine(ticks)
    collector = ReplayCollector(engine)

    s1 = collector.snapshot()
    assert collector.snapshot_at == ticks[0].ts
    assert s1 is not None

    s2 = collector.snapshot()
    assert collector.snapshot_at == ticks[1].ts
    assert s2 is not None

    s3 = collector.snapshot()
    assert collector.snapshot_at == ticks[2].ts
    assert s3 is not None

    s4 = collector.snapshot()
    assert s4 is None
    # snapshot_at stays at last seen value
    assert collector.snapshot_at == ticks[2].ts
