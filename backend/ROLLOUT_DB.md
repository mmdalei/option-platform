# Rollout دیتابیس کاربر — مسیر A (توصیه‌شده)

**هدف:** `options.db` کاربر (فعلاً live، ۲۳۰۴ контракт / ۳۷۸۱۵ quote، بدون جدول `meta`) را برند `live` کنیم بدون اینکه فایل اصلی دست بخورد.

## مراحلی که کاربر باید اجرا کند (PowerShell)

```powershell
cd C:\Users\Ali96\Desktop\option-platform\backend

# ۱) بکاپ فایل اصلی روی دسکتاپ (هرگز حذف نشود)
Copy-Item .\options.db "$env:USERPROFILE\Desktop\options_backup_20261125.db"

# ۲) کپی به فایل جدید برند شده (در gitignore است، commit نمی‌شود)
Copy-Item .\options.db .\options_live.db

# ۳) برچسب‌گذاری به منبع live (فقط جدول meta نوشته می‌شود؛ ساختار contracts/quotes دست‌نخورده می‌ماند)
python tools\label_db.py --source live --db sqlite:///./options_live.db --force
# انتظار خروجی: tagged source='live', schema_version=2

# ۴) .env را تنظیم کنید (DATABASE_URL به فایل جدید اشاره کند)
# اگر .env وجود ندارد، از .env.example کپی کنید و این خط را اضافه/تغییر دهید:
# DATABASE_URL=sqlite:///./options_live.db

# ۵) اجرا و بررسی
uvicorn main:app --reload
# سپس مرورگر: http://127.0.0.1:8000/api/health
# انتظار: "source": "live"
```

## چرا مسیر A؟

- فایل اصلی `options.db` **هیچ‌وقت بازنویسی نمی‌شود** — فقط کپی برندسازی می‌شود.
- دیتابیس live و demo هرگز یک فایل نمی‌شوند → از `SourceMismatchError` در startup محفوظ می‌مانیم.
- اگر مطمئن نیستید که `options.db` live است، مسیر B را انتخاب کنید: `options.db` را به `options_unknown_<تاریخ>.db` تغییر نام دهید و با دیتابیس خالی شروع کنید.

## نکات مهم

- اگر `DATABASE_URL` تنظیم نشده باشد، پیش‌فرض `options_live.db` ساخته می‌شود (خالی) و `options.db` قدیمی شما استفاده **نمی‌شود** — `.env` را حتماً تنظیم کنید.
- هر دیتابیس بدون brند `meta` با داده → برنامه به صورت عمدها بالا نمی‌آید (ضمانت M3a).
- فایل‌های `*.db` در `.gitignore` هستند — هرگز به گیت commit نشوند.

## تایید موفقیت

`/api/health` باید برگرداند:
```json
{
  "status": "ok",
  "source": "live",
  ...
  "raw_archive": { "enabled": true, ... }
}
```
