# CHANGELOG — دور سیزدهم SubCraft (پیاده‌سازی کامل همه ۷ پیشنهاد)

> این تغییرات روی آخرین نسخه گیت‌هاب (`318ef72` — دور دوازدهم) اعمال شده‌اند.
> **قانون ثابت رعایت شد:** فایل `LICENSE` دست نخورده، همه قابلیت‌های جدید اختیاری‌اند، هیچ CSS پیش‌فرضی تغییر نکرده و ظاهر فارسی پیش‌فرض قالب `default` کاملاً حفظ شده است.

## فایل‌های تغییریافته / اضافه‌شده
- `panel/panel.py`
- `src/sub.src.html`
- `tests/test_subcraft.py` (جدید)
- `.github/workflows/ci.yml` (جدید)
- `.gitattributes` (جدید — تضمین `eol=lf` برای `*.sh`)
- `install.sh` (تبدیل به LF)

## ۷ مورد پیاده‌سازی‌شده از `docs/SUGGESTIONS.md`

### ۱) لینک‌های پشتیبانی و شبکه‌های اجتماعی (`social`)
- کلید اختیاری `social: {support, telegram, instagram, website}` در `config.json`.
- همه لینک‌ها با `_safe_url()` اعتبارسنجی می‌شوند (`javascript:` مسدود می‌شود).
- UI در کارت `🏷 برند، لوگو و رفتار صفحه` اضافه شد.

### ۲) بکاپ و بازیابی یک‌کلیکی همه قالب‌ها با ZIP
- `GET /api/backup-zip`: خروجی فشرده ZIP از کل `templates/` با `Cache-Control: no-store`.
- `POST /api/restore-zip`: بازیابی امن با بررسی **path traversal** (`..`، مسیر مطلق، `:`، نام‌های غیرمجاز)، رد `symlink`، سقف `200` فایل و سقف `30 MB` بازشده.
- دکمه‌های `🗜 بکاپ همه قالب‌ها (ZIP)` و `📂 بازیابی بکاپ ZIP` در کارت قالب‌ها.

### ۳) تست خودکار (`tests/`) و GitHub Actions CI
- فایل `tests/test_subcraft.py` با `unittest` استاندارد پایتون (بدون وابستگی خارجی) برای بررسی `py_compile`، تگ‌های Go template، `lite_mode`، امنیت هدرها/Bearer auth، بکاپ/بازیابی ZIP و تاریخچه نسخه‌ها.
- فایل `.github/workflows/ci.yml` برای اجرای خودکار `bash -n install.sh` و `python -m unittest discover -s tests -v` در هر Push و PR.
- افزودن `.gitattributes` با `*.sh text eol=lf` تا فایل `install.sh` روی ویندوز/لینوکس همیشه LF بماند.

### ۴) دوزبانه واقعی صفحه اشتراک (FA / EN)
- تکمیل دیکشنری `I18N` و افزودن `data-i18n` به تب‌ها، کپشن حجم، برچسب‌های آمار (`حجم باقی‌مانده`، `حجم کل`، `دانلود`، `آپلود`، `تاریخ انقضا`، `زمان باقی‌مانده`)، عنوان بخش‌ها، دکمه‌های کپی/دانلود/اشتراک‌گذاری/تمدید، پیام نبود نتیجه و placeholder جستجو.
- متن‌های فارسی پیش‌فرض دقیقاً مثل قبل داخل HTML حفظ شده‌اند.

### ۵) تاریخچه نسخه‌های هر قالب روی سرور (۵ نسخه آخر)
- با هر بار ذخیره (`POST /api/config`)، نسخه قبلی در `templates/<name>/history/` نگهداری می‌شود (سقف ۵ نسخه، اتمیک).
- اندپوینت‌های `GET /api/history?name=<tpl>` و `POST /api/history-restore` + نمایش لیست تاریخچه و دکمه `بازگردانی` در کارت قالب‌ها.

### ۶) ویرایشگر آموزش اتصال (`tutorials`) و متن کارت کشورها (`country_texts`)
- کلید اختیاری `tutorials: [{title, steps}]` برای جایگزینی ایمن (با `html.escape`) آموزش‌های صفحه اشتراک.
- کلید اختیاری `country_texts: {country_fa: {sub, fact}}` که در `SC_OPTS.country_texts` تزریق و در `applyCountry()` ادغام می‌شود.
- کارت‌های جمع‌شونده `📚 ویرایشگر آموزش اتصال` و `🌍 ویرایش متن کارت کشورها` در تب `📝 محتوا و پلن‌ها`.

### ۷) نسخه سبک صفحه اشتراک (`lite_mode`)
- گزینه اختیاری `lite_mode: true` در بخش برند/رفتار: حذف جاسازی `base64` تصاویر سنگین کشورها و کاهش حجم `sub.html` از **~۶٫۶ MB به کمتر از ۵۰۰ KB (حدود ۲۲۰ KB)**. (پشتیبانی از `lite_countries` هم برای جاسازی انتخابی فعال است.)

## نتایج تست‌ها
- `python -m unittest discover -s tests -v`: **`Ran 6 tests in 8.718s — OK`**.
- `verify_r8.py`: **`sub.src.html markers: OK`**, **`Go template tags intact: OK`**.
- `node --check` روی هر ۳ اسکریپت (`sub_r8_0.js`, `sub_r8_1.js`, `ui_r13.js`): **همگی exit `0`**.
- `bash -n install.sh`: **exit `0`** (پس از افزودن `.gitattributes` و تبدیل به LF).
- **رگرسیون `default`**: تنها تغییر در خروجی پیش‌فرض، صفت‌های بی‌اثر `data-i18n`، دیکشنری `I18N` و fallback اختیاری `SC_OPTS.country_texts` است (هیچ تغییری در CSS یا ظاهر فارسی پیش‌فرض).
