"""
tests/test_symbols.py - offline tests for M7 (symbols.toml loader).
"""
from __future__ import annotations

from pathlib import Path

from symbols import load_symbols


def test_load_symbols_from_repo_root():
    cfg = load_symbols()
    assert "اهرم" in cfg.symbols
    assert cfg.symbols["اهرم"].symbol == "اهرم"
    assert cfg.symbols["اهرم"].source == "live"
    assert cfg.symbols["اهرم"].exchange == "tse"


def test_demo_symbol():
    cfg = load_symbols()
    assert cfg.symbols["demo1"].source == "demo"


def test_dividend_sources_loaded():
    cfg = load_symbols()
    assert cfg.dividend_sources.get("tse") == "https://cdn.tsetmc.com"


def test_load_from_custom_path(tmp_path):
    custom = tmp_path / "symbols.toml"
    custom.write_text(
        '[symbols.test]\nsymbol="X"\nunderlying="Y"\nsource="demo"\nexchange="demo"\n',
        encoding="utf-8",
    )
    cfg = load_symbols(custom)
    assert cfg.symbols["test"].symbol == "X"
    assert cfg.dividend_sources == {}
