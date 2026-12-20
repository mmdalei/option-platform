"""تست‌های کوچک برای تایید خواندن مقادیر از Settings (Refactor مابقی)."""

from config import Settings


def test_liq_max_spread_from_settings_default():
    """liq_max_spread باید از تنظیمات خوانده شود و پیش‌فرض ۰.۱۰ باشد."""
    s = Settings()
    assert s.liq_max_spread == 0.10
