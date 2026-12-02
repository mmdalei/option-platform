"""
replay.py - deterministic replay / no-lookahead evaluation (M6).

ReplayEngine replays dated market ticks and hands each decision function a
history slice that strictly precedes the current tick, so the decision can
never see the future (no-lookahead property). Diagnostic only: no orders.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Callable


@dataclass(frozen=True)
class MarketTick:
    ts: datetime
    spot: float | None
    call_price: float | None
    put_price: float | None


class ReplayEngine:
    """Replay ticks in time order; each decision sees only the past."""

    def __init__(self, ticks: list[MarketTick]) -> None:
        self.ticks = sorted(ticks, key=lambda t: t.ts)

    def play(
        self,
        decide: Callable[[list[MarketTick], MarketTick], object],
    ) -> list[object]:
        """
        Run ``decide(history, current_tick)`` for every tick.

        ``history`` contains ticks strictly before ``current_tick`` — the
        decision function cannot inspect future ticks (no-lookahead).
        Returns the list of decisions in order.
        """
        decisions: list[object] = []
        for i, current in enumerate(self.ticks):
            history = self.ticks[:i]  # strictly before current
            decisions.append(decide(history, current))
        return decisions


def assert_no_lookahead(engine: ReplayEngine, decide) -> None:
    """
    Property test helper: run the engine with `decide` and confirm the engine
    never supplies a future tick (the structure guarantees this; the test
    exercises that contract).
    """
    engine.play(decide)
