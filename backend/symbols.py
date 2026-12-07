"""
symbols.py - symbols under observation and dividend sources (M7).

Loads symbols.toml (repository root). Editable by the user to track custom
underlyings; nothing here is hard-coded market data.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import tomllib


@dataclass(frozen=True)
class SymbolConfig:
    symbol: str
    underlying: str
    source: str        # "live" | "demo" | "replay"
    exchange: str


@dataclass(frozen=True)
class SymbolsConfig:
    symbols: dict[str, SymbolConfig]
    dividend_sources: dict[str, str]


def load_symbols(path: str | Path = "symbols.toml") -> SymbolsConfig:
    p = Path(path)
    if not p.is_absolute():
        p = Path(__file__).resolve().parent.parent / p
    with open(p, "rb") as fh:
        data = tomllib.load(fh)

    symbols: dict[str, SymbolConfig] = {}
    for key, val in data.get("symbols", {}).items():
        symbols[key] = SymbolConfig(
            symbol=val["symbol"],
            underlying=val["underlying"],
            source=val["source"],
            exchange=val["exchange"],
        )
    return SymbolsConfig(
        symbols=symbols,
        dividend_sources=data.get("dividend_sources", {}),
    )
