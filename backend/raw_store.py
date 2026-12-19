"""
raw_store.py - append-only raw market-feed archive (M3b).

Layout (one tree per source):
    backend/data/raw/<source>/<YYYY-MM-DD>/<HHMMSS.mmm>Z.json.gz   gzip of the raw collector payload
    backend/data/raw/<source>/<YYYY-MM-DD>/index.jsonl             one JSON line per stored file

Policy (all configurable via .env):
  * a file is written only when the feed CONTENT changed since the last stored poll
  * stored polls are never closer together than RAW_MIN_INTERVAL seconds
  * writing stops when RAW_MAX_MB_PER_DAY would be exceeded (no auto-delete)
  * both the .json.gz and the index line use atomic temp+rename
  * demo and live never share a folder; nothing is ever written to the live folder
    when the source is demo and vice-versa
"""
from __future__ import annotations

import gzip
import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


class RawStore:
    """Append-only archive of raw collector payloads."""

    def __init__(
        self,
        source: str,
        root: str | Path = "data/raw",
        max_mb_per_day: float = 100.0,
        min_interval: float = 60.0,
    ) -> None:
        self.source = source
        # resolve relative to the backend directory so behaviour is identical
        # regardless of the current working directory
        self.root = Path(root)
        if not self.root.is_absolute():
            self.root = Path(__file__).resolve().parent / self.root
        self.max_mb_per_day = max_mb_per_day
        self.min_interval = min_interval
        self._last_stored_at: float | None = None        # unix timestamp (utc) of last stored fetch
        self._daily_day: str | None = None               # YYYY-MM-DD of _daily_bytes
        self._daily_bytes = 0

    # -- public API ---------------------------------------------------------
    def maybe_store(
        self,
        payload: dict[str, Any],
        fetched_at: datetime,
        changed: bool,
    ) -> dict[str, Any]:
        """
        Store the payload if it is worth storing.

        Returns a dict with ``stored`` (bool) and either ``path``/``bytes``/``sha256``
        (when stored) or ``reason`` (when not).
        """
        now_day = fetched_at.astimezone(timezone.utc).strftime("%Y-%m-%d")
        fetched_ts = fetched_at.astimezone(timezone.utc).timestamp()

        # reset the daily counter at midnight UTC
        if self._daily_day != now_day:
            self._daily_day = now_day
            self._daily_bytes = self._day_size_on_disk(now_day)

        if not changed:
            return {"stored": False, "reason": "unchanged"}

        if (
            self._last_stored_at is not None
            and (fetched_ts - self._last_stored_at) < self.min_interval
        ):
            return {"stored": False, "reason": "min_interval"}

        body = json.dumps(payload, separators=(",", ":")).encode("utf-8")
        gz = gzip.compress(body)

        quota_bytes = self.max_mb_per_day * 1_000_000
        if self._daily_bytes + len(gz) > quota_bytes:
            return {"stored": False, "reason": "daily_quota"}

        day_dir = self.root / self.source / now_day
        day_dir.mkdir(parents=True, exist_ok=True)

        stamp = fetched_at.astimezone(timezone.utc).strftime("%H%M%S.%f")[:-3] + "Z"
        gz_name = f"{stamp}.json.gz"
        gz_path = day_dir / gz_name

        # اگر نام فایل تکراری باشد (دو poll در یک میلی‌ثانیه)، پسوند یکتا اضافه کن
        # تا آرشیو هرگز داده را overwrite نکند.
        if gz_path.exists():
            counter = 1
            while True:
                gz_name = f"{stamp}-{counter}.json.gz"
                gz_path = day_dir / gz_name
                if not gz_path.exists():
                    break
                counter += 1

        tmp_name = f".{gz_name}.tmp-{os.getpid()}"
        tmp_path = day_dir / tmp_name

        sha = hashlib.sha256(gz).hexdigest()
        try:
            with open(tmp_path, "wb") as fh:
                fh.write(gz)
            os.replace(tmp_path, gz_path)  # atomic rename
        except Exception:
            tmp_path.unlink(missing_ok=True)
            raise

        # append one line to index.jsonl, atomically
        record = {
            "fetched_at": fetched_at.astimezone(timezone.utc).isoformat(timespec="milliseconds"),
            "source": self.source,
            "sha256": sha,
            "rows": len(payload.get("instrumentOptMarketWatch", [])) if isinstance(payload, dict) else 0,
            "size": len(gz),
            "file": gz_name,
        }
        line = json.dumps(record, separators=(",", ":")) + "\n"
        index_path = day_dir / "index.jsonl"
        idx_tmp = index_path.with_name(f".index.jsonl.tmp-{os.getpid()}")
        existing = index_path.read_text(encoding="utf-8") if index_path.exists() else ""
        idx_tmp.write_text(existing + line, encoding="utf-8")
        os.replace(idx_tmp, index_path)

        self._daily_bytes += len(gz)
        self._last_stored_at = fetched_ts

        return {"stored": True, "path": str(gz_path), "bytes": len(gz), "sha256": sha}

    # -- helpers ------------------------------------------------------------
    def _day_size_on_disk(self, day: str) -> int:
        total = 0
        day_dir = self.root / self.source / day
        if day_dir.exists():
            for p in day_dir.rglob("*.json.gz"):
                total += p.stat().st_size
        return total

    def status(self) -> dict[str, Any]:
        """JSON-serialisable summary for /api/health."""
        now_day = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        if self._daily_day != now_day:
            self._daily_day = now_day
            self._daily_bytes = self._day_size_on_disk(now_day)
        day_dir = self.root / self.source / now_day
        files = 0
        if day_dir.exists():
            files = sum(
                1 for p in day_dir.iterdir() if p.is_file() and p.name.endswith(".json.gz")
            )
        quota_bytes = self.max_mb_per_day * 1_000_000
        return {
            "enabled": True,
            "root": str(self.root),
            "source": self.source,
            "day": now_day,
            "stored_today": files,
            "bytes_today": self._daily_bytes,
            "max_mb_per_day": self.max_mb_per_day,
            "min_interval_seconds": self.min_interval,
            "quota_remaining_mb": round(max(0.0, quota_bytes - self._daily_bytes) / 1_000_000, 3),
        }
