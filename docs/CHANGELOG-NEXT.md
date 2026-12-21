# CHANGELOG — دور پنجم پنل SubCraft (امنیت، پایداری، سرعت + ۳ بهبود جدید)

> این تغییرات روی آخرین نسخه گیت‌هاب (`26d6499` — دور چهارم) اعمال شده‌اند.
> **قانون ثابت رعایت شد:** فقط `panel/panel.py` تغییر کرده، `src/sub.src.html` دست نخورده و قالب `default` **بایت‌به‌بایت یکسان** باقی مانده است (`bba7e3d35fc843ce`).

## فایل‌های تغییریافته
- `panel/panel.py`

## ۱) امنیت و پایداری
- **جلوگیری از XSS و تزریق URL/CSS در `render()` و `plans_html()`**:
  - `brand_name` و `logo_text` با `html.escape()` امن شدند.
  - `bot_url` و `channel_url` و لینک دکمه‌های `custom_blocks` و دکمه خرید در `plans_html()` با `_safe_url()` محدود به `http://`، `https://` و `tg://` شدند (`javascript:` مسدود می‌شود).
  - رنگ‌ها (`accent1/2`, `bg_color`, `card_color`, `border_color`, `text_color`, `muted_color`) با `_col()` و اعداد (`font_scale`, `card_radius`, `section_gap`, `border_width`, `section_styles`) با `_num()` اعتبارسنجی شدند.
  - کلیدهای `section_styles` و `hidden_sections` با `_KEY_RE` (`^\w+$`) فیلتر شدند تا تزریق CSS در `[data-sec='...']` ممکن نباشد.
  - هر `</style` در `custom_css` با `_safe_css()` خنثی می‌شود.
- **محدودیت حجم درخواست POST (`MAX_BODY = 12 MB`)** و کنترل `Content-Length` نامعتبر (پاسخ `400` / `413`).
- **اعتبارسنجی آپلود عکس (`/api/photo`)**: محدودیت حجم `5 MB`، بررسی magic bytes واقعی تصاویر (`WebP`, `PNG`, `JPEG`, `GIF`)، نوشتن اتمیک با فایل موقت (`.tmp` + `os.replace`) و پیام خطای JSON واضح در UI.
- **اعتبارسنجی نوع در `/api/config`**: رد کردن ورودی غیر از شیء JSON (`dict`).
- **ذخیره اتمیک `config.json`** در `save_cfg()` با `.tmp` + `os.replace()` تا در صورت قطع ناگهانی فایل خراب نشود.
- **هدرهای امنیتی HTTP**: `X-Content-Type-Options: nosniff`، `Referrer-Policy: no-referrer` و `X-Frame-Options: SAMEORIGIN` روی پاسخ‌های HTML.

## ۲) سرعت و کش
- **فشرده‌سازی خودکار `gzip`** برای پاسخ‌های HTML و JSON بزرگ‌تر از 1 KB (کاهش حجم پنل از **۲۱۷ KB به ۱۳۰ KB — حدود ۶۰٪ حجم اصلی**).
- **کش حافظه‌ای `src/sub.src.html` و لیست `images/`** (`_read_src()` و `_list_images()` با بررسی `mtime`) تا هر پیش‌نمایش زنده فایل ۲۲۳ KB را دوباره از دیسک نخواند.
- **`Cache-Control: private, max-age=3600` و `ETag` / `304 Not Modified`** روی `/images/*.webp` و حذف `?v=Date.now()` سراسری در `renderPhotos()` (فقط عکس تازه‌آپلودشده cache-bust می‌شود) + `decoding="async"`.

## ۳) ۳ بهبود جدید و اختیاری
1. **میانبر کیبورد ذخیره (`Ctrl+S` / `⌘+S`)** در کل پنل.
2. **هشدار حجم زیاد `config.json`** روی نشانگر `● ذخیره نشده` وقتی حجم تنظیمات (معمولاً به‌خاطر عکس پس‌زمینه/لوگو) از `400 KB` بیشتر شود.
3. **دکمه `↗ تمام‌صفحه`** در نوار بالای پیش‌نمایش (`.pro-pv-bar`) برای باز کردن پیش‌نمایش زنده `draft` در تب جدید.

## ۴) نتایج تست‌ها
- `python -m py_compile panel/panel.py`: **موفق (۰ خطا)**.
- `node --check ui_r5.js`: **موفق (۰ خطا)**.
- **رگرسیون قالب `default`** نسبت به `26d6499`: `default exact match: True` (SHA: `bba7e3d35fc843ce`).
- **تست امنیت و سرعت (`verify_r5.py`)**: **`ALL R5 SECURITY & PERF CHECKS OK`**
  - `UI gzip`: `217 KB -> 130 KB (60%)`
  - `image ETag/304`: `OK`
  - `XSS/CSS injection checks` (شامل کشف و رفع نشت `javascript:` در `plans_html`): `OK`
  - `fake photo upload rejected (400)`: `OK`
  - `oversized POST (413)`: `OK`
- **تست جریان کامل کاربر تازه (`flow_r4.py`)**: **`FLOW TEST COMPLETE. Issues found: 0`**.
