"""
backend/tools/probe_tsetmc.py - یک-shot استخراج خام TSETMC (فقط خواندن).

یک لحظه از بازار elected را از طریق TSETMCCollector موجود در مخازن می‌گیرد و
پreté-پ亍 payload خام (بدون تغییر) را در backend/samples/tsetmc_raw_YYYYMMDD_HHMMSS.json
ذخیره می‌کند.

محدودیت‌ها:
  * به دیتابیس وصل نمی‌شود (save_snapshot / RawStore صدا نمی_ZNند).
  * Network را صدا می‌زند اما در این محیط قابل اجرا نیست (بدون دسترسی به TSETMC).
  * فقط py_compile و کل pytest را اجرا می‌کنیم.
"""

from __future__ import annotations

import asyncio
import json
import sys
from datetime import datetime
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))

from config import Settings
from tsetmc_collector import TSETMCCollector, CollectorError


def main() -> int:
    settings = Settings()
    collector = TSETMCCollector(settings)

    try:
        snapshot = asyncio.run(collector.fetch_snapshot())
    except CollectorError as exc:
        print(f"خطای شبکه یا پاسخ نامعتبر از TSETMC: {exc}", file=sys.stderr)
        return 1
    except Exception as exc:  # httpx.HTTPError و سایر خطاهای شبکه
        print(f"خطای شبکه در دسترسی به TSETMC: {exc}", file=sys.stderr)
        return 1

    samples_dir = BACKEND / "samples"
    samples_dir.mkdir(parents=True, exist_ok=True)

    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    out_path = samples_dir / f"tsetmc_raw_{stamp}.json"

    payload = snapshot.raw if snapshot.raw is not None else {}
    out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    row_count = len(snapshot.options)
    local_now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    print(f"فایل ذخیره‌شده: {out_path.resolve()}")
    print(f"تعداد ردیف‌ها: {row_count}")
    print(f"زمان محلی: {local_now}")
    print("هشدار: بازار باز/بسته بود؟ دستی یادداشت کن.")

    return 0


if __name__ == "__main__":
    sys.exit(main())
