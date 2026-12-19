# PROJECT_STATE — Logo Maker (لوگوساز)

> این فایل «حافظهٔ پروژه» است. در چت جدید ZIP را بده و بنویس: «ادامه بده». اگر Manual.html را باز می‌کنی: ده خط اولش فونت base64 است، آن را چاپ نکن.

## 1) خلاصه
- برنامهٔ محلی ساخت لوگو از **متن** (نام برند + شعار اختیاری): ده‌ها طرح شیک، SVG، خروجی بدون پس‌زمینه و با پس‌زمینه. بدون عکس، بدون AI/API.
- نسخهٔ فعلی: **0.1.0** · مرحلهٔ ۱ از ۹ · تاریخ: 2026-12-19
- وضعیت: پوسته، i18n، ۵ تم، تست و CI آماده؛ موتور لوگو هنوز نیست.

## 2) پلتفرم، زبان، فناوری، ترجیحات
- پلتفرم هدف: Linux (Ubuntu 26 اولویت)؛ Windows 11 فقط برای توسعه. بدون اندروید (و هرگز Android Studio).
- زبان‌های برنامه: fa (rtl)، ckb سۆرانی (rtl)، en (ltr). متن فقط در `core/locales/*.json`.
- فناوری: Python 3.12+، Django 5.2–6.0، SQLite، HTML/CSS/JS ساده، whitenoise. تنها وابستگی‌ها: Django و whitenoise.
- مخزن: ریپوی **خصوصی** GitHub. دستورها: bash اول، سپس PowerShell.
- ترجیحات کاربر: صحبت فارسی؛ کد و کامنت و docstring انگلیسی؛ هر پیام فقط یک مرحله؛ ZIP کامل `Logo-Maker-vX.Y.Z.zip`؛ حدس نزن، سؤال کوتاه بپرس؛ ریشه‌یابی نه وصله.
- ورودی‌ها: فقط متن. SVG فقط برای ساخت/خروجی (نه آپلود). فونت ~۳۰ عدد + قابلیت افزودن فونت کاربر. نماد: Lucide (MIT) + شکل‌های هندسی. خروجی: PNG شفاف، PNG با پس‌زمینه، SVG، PDF، ICO/favicon، اندازه‌های شبکه‌های اجتماعی.

## 3) تصمیم‌های معماری (و دلیل)
- ترجمهٔ JSON سفارشی (`core/i18n.py`) به‌جای gettext: بدون `msgfmt`، افزودن زبان با یک فایل، تست هم‌خوانی کلیدها.
- بدون session/auth/admin: برنامهٔ تک‌کاربرهٔ محلی؛ سطح حمله حداقل. زبان در کوکی `lm_lang`، تم در localStorage `lm-theme`.
- CSP سخت (`script-src 'self'`, `style-src 'self'`): هیچ inline script/style/onclick مجاز نیست (تست می‌کند). اگر مراحل بعد نیاز به شل‌کردن داشتند، با دلیل اعلام شود.
- whitenoise با `WHITENOISE_USE_FINDERS`: استاتیک بدون collectstatic. DEBUG پیش‌فرض خاموش.
- کلید مخفی خودکار در `data/secret_key.txt` (خارج از گیت) یا env `LOGO_MAKER_SECRET_KEY`.
- رنگ‌ها فقط در `static/css/tokens.css` (hsl). swatch هر تم با `data-theme` روی خود المان. کنتراست در تست WCAG سنجیده می‌شود (متن ≥۷، بقیه ≥۴٫۵).
- دقیقاً ۵ تم: porcelain, sand, mint (روشن)، slate (تیره آرام)، aurora (دلخواه). تست این را قفل می‌کند.
- فونت رابط: Vazirmatn woff2 در `static/ui/fonts`. فونت‌های لوگو جدا در `assets/fonts` (با اسکریپت؛ داخل گیت نیست).
- برنامه‌ریزی مرحلهٔ ۲: متن ← path با `fontTools` + `uharfbuzz` (shaping درست فارسی/سورانی، SVG مستقل از فونت)، PNG/PDF از همان مسیرها (بدون Chromium).

## 4) نقشهٔ فایل‌ها
- `manage.py` · `requirements.txt` · `.gitignore` · `README.md` · `CHANGELOG.md`
- `config/settings.py` تنظیمات · `config/urls.py` · `config/version.py` (تنها منبع نسخه) · `wsgi.py` `asgi.py`
- `core/i18n.py` ترجمه و تشخیص زبان · `core/themes.py` فهرست تم‌ها · `core/views.py` صفحه‌ها/تعویض زبان/health/خطاها
- `core/middleware/language.py` · `core/middleware/security.py` (CSP) · `core/context_processors.py` · `core/templatetags/i18n_tags.py` (`{% t %}`)
- `core/locales/{fa,ckb,en}.json` (۴۰ کلید) · `core/tests/` (۳۹ تست: i18n, views, themes, hygiene; `colors.py` ابزار کنتراست)
- `templates/base.html`, `partials/{header,footer}.html`, `core/home.html`, `404.html`, `500.html`
- `static/css/{tokens,base,components}.css` · `static/js/{theme-init,app}.js` · `static/img/favicon.svg` · `static/ui/fonts/vazirmatn.woff2`
- `scripts/run.sh` / `run.ps1` (run|test|check|fonts) · `scripts/fetch_fonts.py` (git sparse-checkout، ۳۰ فونت → `assets/fonts/`)
- `.github/workflows/ci.yml` (Python 3.12/3.13، گزارش در Summary + Artifact)
- `docs/PROJECT_STATE.md` · `docs/Manual.html` (۱۶ بخش، ۵ تم، مستقل)

## 5) مرحله‌ها
- ✅ ۱ اسکلت، i18n، ۵ تم، تست و CI، مستندات (0.1.0)
- ⏳ ۲ موتور لوگو: متن ← path، فونت‌ها + فیلتر پوشش حروف، قالب‌های چیدمان، پالت‌ها، شبکهٔ ده‌ها گزینه
- ⏳ ۳ نماد (Lucide)، شکل‌ها، قاب‌ها، ترکیب نماد+متن
- ⏳ ۴ مدیریت فونت کاربر (افزودن/حذف/اعتبارسنجی)
- ⏳ ۵ ویرایش و ترکیب، علاقه‌مندی ⭐، «مشابه این بساز»
- ⏳ ۶ خروجی‌ها (PNG/SVG/PDF/ICO/اندازه‌های اجتماعی/ZIP)
- ⏳ ۷ SQLite، تاریخچه، Backup/Restore
- ⏳ ۸ صفحهٔ عیب‌یابی و لاگ قابل کپی، دسترس‌پذیری
- ⏳ ۹ بستهٔ .deb/AppImage با Actions

## 6) باگ‌ها و بدهی‌های شناخته‌شده
- ظاهر بصری روی مرورگر واقعی **تست نشده** (محیط ساخت مرورگر ندارد). فقط: تست HTTP، تست‌های واحد، و jsdom برای JS.
- `run.ps1` روی Windows و `ci.yml` روی GitHub واقعی اجرا نشده‌اند.
- ترجمهٔ سۆرانی را فرد بومی بازبینی نکرده است.
- فهرست تم‌ها در `theme-init.js` تکرار شده؛ تست با `themes.py` هم‌خوانی را قفل می‌کند.
- `check --deploy` سه هشدار HTTPS می‌دهد؛ عمداً (اجرای محلی HTTP).
- فونت‌های لوگو در گیت نیستند؛ تست‌های مرحلهٔ ۲ باید فونت کوچک تستی را داخل ریپو بگذارند یا CI فونت بگیرد (تصمیم در مرحلهٔ ۲).
- بررسی پوشش سورانی فونت‌ها فقط روی فایل اول هر خانواده بود؛ مرحلهٔ ۲ باید هر فایل را جدا بسنجد.

## 7) سؤال‌های باز / منتظر کاربر
- ⏸ نتیجهٔ چک‌لیست تست 0.1.0 (در Manual بخش «چه چیزی جدید است»).
- ⏸ نظر دربارهٔ ۵ تم (کدام را دوست ندارد) و بازبینی متن سۆرانی.
- ❓ هیچ سؤال فنی دیگری باز نیست.

## 8) قدم بعدی دقیق
بعد از تأیید تست‌ها، در چت جدید بنویس: «ZIP پیوست است. مرحلهٔ ۲ (موتور لوگو) را شروع کن.»

## 9) CHANGELOG کوتاه
- 0.1.0 (2026-12-19): مرحلهٔ ۱ — اسکلت Django، i18n سه‌زبانه، ۵ تم، CSP، اسکریپت‌های اجرا و فونت، ۳۹ تست، CI، مستندات.
