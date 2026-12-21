# CHANGELOG — دور یازدهم SubCraft (رفع یافته‌های تست امنیتی)

> این تغییرات روی آخرین نسخه گیت‌هاب (`d795761` — دور دهم) اعمال شده‌اند.
> **قانون ثابت رعایت شد:** فقط `panel/panel.py` تغییر کرده، فایل‌های `LICENSE` و `src/sub.src.html` کاملاً دست‌نخورده‌اند و قالب `default` **بایت‌به‌بایت یکسان** باقی مانده است (`d88c4e6eb843d7ea`).

## فایل‌های تغییریافته
- `panel/panel.py`

## یافته‌های امنیتی رفع‌شده
1. **پنهان کردن نسخه پایتون در هدر `Server`**:
   - مقداردهی `server_version = 'SubCraft'`، `sys_version = ''` و بازنویسی `version_string()` روی کلاس `H` تا هدر پاسخ صرفاً `Server: SubCraft` باشد و اطلاعاتی از نسخه Python یا `BaseHTTP` لو نرود.
2. **Rate-limit بر اساس IP برای تلاش‌های ناموفق توکن**:
   - پیاده‌سازی thread-safe با `_AUTH_LOCK` و `_AUTH_FAILS` (بازه `60s`، سقف `10` تلاش ناموفق).
   - پس از ۱۰ تلاش ناموفق، پاسخ **`429 Too Many Requests`** همراه با هدر **`Retry-After: 60`** و تأخیر `0.25s` روی حدس‌های اشتباه برگردانده می‌شود.
   - **کاربر دارای توکن صحیح هرگز قفل نمی‌شود** و با ورود موفق، سابقه خطای آن IP پاک می‌شود.
3. **افزودن `Cache-Control: no-store` و پشتیبانی از هدر `Authorization: Bearer`**:
   - پیش‌فرض تمام پاسخ‌های پنل، API، خطای `401` و `429` و خروجی `/api/export-html` دارای `Cache-Control: no-store` و `Pragma: no-cache` شد.
   - کش تصاویر `/images/*.webp` (`private, max-age=3600` + `ETag`/`304`) حفظ شده است.
   - پشتیبانی از هدر `Authorization: Bearer <token>` در `_token_from_req()` اضافه شد و `?token=<token>` برای سازگاری کامل همچنان فعال است.

## نتایج تست‌ها
- `python -m py_compile panel/panel.py`: **موفق (۰ خطا)**.
- **رگرسیون قالب `default`** نسبت به `d795761`: `default exact match: True` (SHA: `d88c4e6eb843d7ea`).
- **تست امنیتی دور یازدهم (`verify_r11.py`)**: **`ALL R11 SECURITY CHECKS OK`**
  - `Server header & no-store`: `OK -> SubCraft | no-store`
  - `UI no-store`: `OK`
  - `image cache preserved`: `OK`
  - `Authorization Bearer`: `OK`
  - `rate-limit 429 + Retry-After`: `OK`
  - `valid token never locked out`: `OK`
- **تست امنیت و سرعت (`verify_r5.py`)**: **`ALL R5 SECURITY & PERF CHECKS OK`** (`UI gzip: 230 KB -> 133 KB (58%)`).
- **تست جریان کامل کاربر تازه (`flow_r4.py`)**: **`FLOW TEST COMPLETE. Issues found: 0`**.
