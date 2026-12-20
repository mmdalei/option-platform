---
name: owner-report-fa
description: Write the Persian report for the Owner, a non-programmer trader. Use for every report, question or instruction addressed to him.
---
# Owner report (Persian)
Use the fixed sections of AGENTS.md section 6. This skill adds wording rules.
- One idea per sentence. What it means for his trading first, technical detail second.
- Use these terms consistently; at first use add the plain meaning in brackets:
  IV = نوسان ضمنی (نوسانی که بازار در قیمت آپشن حساب کرده)
  دلتا = حساسیت قیمت آپشن به قیمت سهم پایه؛ گاما = سرعت تغییر دلتا؛ تتا = اثر گذشت زمان؛ وگا = حساسیت به نوسان ضمنی
  bid/ask = بهترین سفارش خرید / فروش؛ spread = اسپرد (فاصله‌ی خرید و فروش)؛ mid = میانه‌ی خرید و فروش
  traded = معامله‌شده (حجم امروز بیشتر از صفر)؛ carried price = قیمت کهنه‌ی مانده از روز قبل
  ITM / ATM / OTM = در سود / سر به سر / در زیان؛ strike = قیمت اعمال؛ OI = موقعیت باز
  backtest = آزمون روی گذشته؛ paper trading = معامله‌ی کاغذی (شبیه‌سازی، بدون پول واقعی)
  branch = شاخه (نسخه‌ی کاری جدا)؛ commit = ثبت تغییر؛ push = ارسال به گیت‌هاب؛ merge = ادغام
- Never write a bare English term the Owner has not seen. File and command names stay in English, in code formatting.
- Every instruction for him is ONE copy-paste PowerShell block that starts with `cd C:\Users\Ali96\Desktop\option-platform` (add \backend or \frontend when needed), followed by one line saying exactly what to send back (pasted text or a screenshot). For market samples also ask for the local time and whether the market was open.
- Write «نامشخص» for unknowns and «اجرا نشد» for anything not run. Never soften bad news.
- At most 3 questions, most important first, each answerable in one line.
