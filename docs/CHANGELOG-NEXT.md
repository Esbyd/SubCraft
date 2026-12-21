# CHANGELOG — دور نهم SubCraft (اعمال اصول طراحی `frontend-design` / `taste` / `impeccable` روی پنل)

> این تغییرات روی آخرین نسخه گیت‌هاب (`8b61a90` — دور هشتم) اعمال شده‌اند.
> **قانون ثابت رعایت شد:** فقط بخش استایل پنل (`PRO_CSS`) در `panel/panel.py` ارتقا یافت؛ `src/sub.src.html` دست نخورده و قالب `default` **بایت‌به‌بایت یکسان** باقی مانده است (`d88c4e6eb843d7ea`).

## فایل‌های تغییریافته
- `panel/panel.py` (فقط `PRO_CSS`)

## ۳ بهبود بصری محسوس اعمال‌شده روی UI پنل
1. **سیستم توکن‌های طراحی، عمق سطوح و اسلایدرهای اختصاصی**:
   - تعریف متغیرهای یکپارچه `:root` (`--sc-bg`, `--sc-surface`, `--sc-surface-2`, `--sc-line`, `--sc-line-strong`, `--sc-accent`, `--sc-accent-2`, `--sc-text`, `--sc-muted`, `--sc-r-lg/md/sm`).
   - هایلایت داخلی ظریف (`inset 0 1px 0 rgba(255,255,255,.06)`) و سایه‌های لایه‌ای نرم روی `.card`، `.pro-grp`، `#groupMenu` و `#saveBar` به‌همراه بهینه‌سازی فاصله‌گذاری و تایپوگرافی (`letter-spacing`, `line-height`, `-webkit-font-smoothing`).
   - طراحی مدرن و اختصاصی اسلایدرهای `input[type=range]` با دستگیره گرادیانی و افکت hover.
2. **Micro-interactions، حالت‌های hover/focus-visible و کاهش حرکت**:
   - اضافه شدن `:focus-visible` واضح روی همه عناصر تعاملی (`button`, `input`, `select`, `textarea`, `label.btn`).
   - افکت لمسی نرم (`scale(.97)`) هنگام فشردن دکمه‌ها، transitionهای یکدست روی تب‌ها، پالت‌ها و هدر کارت‌ها، و پالس آرام (`scPulse`) روی نشانگر `● تغییرات ذخیره نشده`.
   - پشتیبانی کامل از `@media (prefers-reduced-motion: reduce)` در کل پنل.
3. **کنتراست بالاتر، اسکرول‌بار ظریف و فریم موبایل در پیش‌نمایش**:
   - افزایش کنتراست برچسب‌ها (`label`) و راهنماها (`.pro-hint`) روی پس‌زمینه تیره.
   - اسکرول‌بار باریک و هماهنگ با تم تاریک پنل.
   - ارتقای ظاهری کادر پیش‌نمایش `.preview` و تبدیل نمای موبایل (`.preview.mob`) به یک **فریم شبیه گوشی** با گوشه‌های گرد، حاشیه ظریف و سایه عمیق.

## نتایج تست‌ها
- `python -m py_compile panel/panel.py`: **موفق (۰ خطا)**.
- `node --check ui_r9.js`: **موفق (۰ خطا)**.
- **رگرسیون قالب `default`** نسبت به `8b61a90`: `default exact match: True` (SHA: `d88c4e6eb843d7ea`).
- **تست امنیت و سرعت (`verify_r5.py`)**: **`ALL R5 SECURITY & PERF CHECKS OK`** (`UI gzip: 230 KB -> 133 KB (58%)`).
- **تست جریان کامل کاربر تازه (`flow_r4.py`)**: **`FLOW TEST COMPLETE. Issues found: 0`**.
