# CHANGELOG — دور دهم SubCraft (ممیزی کامل، رفع باگ واقعی + ۳ بهبود)

> این تغییرات روی آخرین نسخه گیت‌هاب (`ebdfc99` — لایسنس MITNC) اعمال شده‌اند.
> **قانون ثابت رعایت شد:** فایل `LICENSE` و `src/sub.src.html` کاملاً دست‌نخورده‌اند و قالب `default` **بایت‌به‌بایت یکسان** باقی مانده است (`d88c4e6eb843d7ea`).

## فایل‌های تغییریافته
- `panel/panel.py`

## ۱) باگ‌های واقعی کشف و رفع‌شده در ممیزی
- **ایمن‌سازی `/api/update`**:
  - استفاده از `tf.extractall(tmp, filter='data')` (با fallback برای پایتون‌های قدیمی) برای جلوگیری از path traversal و رفع هشدار Python 3.12+.
  - بررسی وجود فایل و اجرای `py_compile.compile(cand, doraise=True)` روی `panel/panel.py` دانلودشده **قبل** از جایگزینی فایل‌های زنده سرور.
  - پاک‌سازی قطعی پوشه `.update-tmp` در بلوک `finally` و صفر کردن کش `_CACHE` پس از آپدیت.
- **باگ کپی کردن قالب خام (`create` با `from_current: true`)**: قبلاً وقتی کاربر از روی یک قالب خام (`sanaei-v6` / `sub-theme-v570`) کپی می‌ساخت، فقط `raw: true` در `config.json` کپی می‌شد ولی فایل `raw.html` کپی نمی‌شد! الان `raw.html` هم همراهش کپی می‌شود.
- **جلوگیری از تغییر ناخواسته `DEFAULT` در حافظه**: جایگزینی `dict(DEFAULT)` با `copy.deepcopy(DEFAULT)` در `load_cfg()` و `create` تا لیست‌ها و دیکشنری‌های تو در تو بین درخواست‌ها و قالب‌ها مشترک نشوند.

## ۲) ۳ بهبود واقعی و اختیاری
1. **تابع اتمیک `_write_json(path, obj)`**: نوشتن امن فایل‌های `config.json` با `.tmp` + `os.replace()`.
2. **اندپوینت وضعیت سلامت `GET /api/health` (نیازمند توکن)**: برمی‌گرداند `{ok, active, templates_count, sub_exists, sub_kb}` برای بررسی سریع سلامت پنل.
3. **دکمه `کپی` (`duplicate`) کنار هر قالب در `#tplList`**: امکان کپی‌برداری یک‌کلیکی از **هر** قالب ذخیره‌شده (نه فقط قالب فعال فعلی).

## ۳) نتایج تست‌ها
- `python -m py_compile panel/panel.py`: **موفق (۰ خطا)**.
- `node --check ui_r10.js`: **موفق (۰ خطا)**.
- **رگرسیون قالب `default`** نسبت به `ebdfc99`: `default exact match: True` (SHA: `d88c4e6eb843d7ea`).
- **تست ممیزی دور دهم (`verify_r10.py`)**: **`ALL R10 AUDIT CHECKS OK`**
  - `GET /api/health` بدون توکن: `401`، با توکن: `200 OK`
  - `duplicate` قالب: `OK`
  - کپی از قالب خام `sanaei-v6` همراه با `raw.html`: `OK`
- **تست امنیت و سرعت (`verify_r5.py`)**: **`ALL R5 SECURITY & PERF CHECKS OK`** (`UI gzip: 230 KB -> 133 KB (58%)`).
- **تست جریان کامل کاربر تازه (`flow_r4.py`)**: **`FLOW TEST COMPLETE. Issues found: 0`**.
