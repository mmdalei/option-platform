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


def test_pricing_params_defaults_come_from_settings():
    """PricingParams spread_wide / price_floor defaults read from Settings (0.05 / 100)."""
    from chain_builder import PricingParams

    s = Settings()
    p = PricingParams(risk_free_rate=0.2, dividend_yield=0.0, day_count=365)
    assert p.spread_wide == s.spread_wide == 0.05
    assert p.price_floor == s.price_floor == 100.0


def test_default_contract_size_from_settings():
    """default_contract_size باید از تنظیمات خوانده شود و پیش‌فرض ۱۰۰۰ باشد."""
    s = Settings()
    assert s.default_contract_size == 1000
