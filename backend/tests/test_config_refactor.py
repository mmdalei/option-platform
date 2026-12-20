"""تست‌های کوچک برای تایید خواندن مقادیر از Settings (Refactor مابقی)."""

from config import Settings


def test_liq_max_spread_from_settings_default():
    """liq_max_spread باید از تنظیمات خوانده شود و پیش‌فرض ۰.۱۰ باشد."""
    s = Settings()
    assert s.liq_max_spread == 0.10


def test_liq_min_volume_from_settings_default():
    """liq_min_volume باید از تنظیمات خوانده شود و پیش‌فرض ۱ باشد."""
    s = Settings()
    assert s.liq_min_volume == 1


def test_min_sleep_seconds_from_settings_default():
    """min_sleep_seconds باید از تنظیمات خوانده شود و پیش‌فرض ۰.۲ باشد."""
    s = Settings()
    assert s.min_sleep_seconds == 0.2


def test_stale_threshold_seconds_from_settings_default():
    """stale_threshold_seconds باید از تنظیمات خوانده شود و پیش‌فرض ۳۰.۰ باشد."""
    s = Settings()
    assert s.stale_threshold_seconds == 30.0
