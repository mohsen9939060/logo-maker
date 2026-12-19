# PROJECT_STATE — Logo Maker (لوگوساز)

> این فایل «حافظهٔ پروژه» است. در چت جدید ZIP را بده و بنویس: «ادامه بده». اگر Manual.html را باز می‌کنی: ده خط اولش فونت base64 است، آن را چاپ نکن.

## 1) خلاصه
- برنامهٔ محلی ساخت لوگو از **متن** (نام برند + شعار اختیاری): ده‌ها طرح شیک، SVG، خروجی بدون پس‌زمینه و با پس‌زمینه. بدون عکس، بدون AI/API.
- نسخهٔ فعلی: **0.2.0** · مرحلهٔ ۲ از ۹ · تاریخ: 2026-12-19
- وضعیت: پوسته + **موتور لوگو** آماده (۱۴ قالب، ۲۸ پالت، ۳۰ فونت، فارسی/سورانی/لاتین/ترکیبی). خروجی‌گیری، نماد، ویرایش و ذخیره هنوز نیست.

## 2) پلتفرم، زبان، فناوری، ترجیحات
- پلتفرم هدف: Linux (Ubuntu 26 اولویت)؛ Windows 11 فقط برای توسعه. بدون اندروید (و هرگز Android Studio).
- زبان‌های برنامه: fa (rtl)، ckb سۆرانی (rtl)، en (ltr). متن فقط در `core/locales/*.json`.
- فناوری: Python 3.12+، Django 5.2–6.0، SQLite، HTML/CSS/JS ساده. وابستگی‌ها: Django، whitenoise، uharfbuzz، fonttools (بدون Chromium/cairo در زمان اجرا).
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
- متن ← path با `uharfbuzz` + `fontTools` (انجام شد): shaping درست فارسی/سورانی، SVG مستقل از فونت. برنامهٔ مرحلهٔ ۶: PNG/PDF از همان مسیرها بدون Chromium (پیشنهاد: `cairosvg` یا رسترساز خودمان؛ تصمیم در مرحلهٔ ۶).
- کارت‌ها `<img src=/logo.svg?...>` هستند (نه SVG درون‌خطی): ID گرادیان‌ها تداخل نمی‌کند و مرحلهٔ ۶ از همین آدرس دانلود می‌دهد.
- `LogoSpec` (layout, font, weight, palette, bg, seed, case, tracking) کوچک و hashable است و در URL می‌رود؛ هر طرح قابل بازسازی دقیق است (پایهٔ مراحل ۵ و ۷). Layout ها فقط `Context → Scene` هستند و با `@layout` ثبت می‌شوند.
- نام بلند (>۲۰ نویسه، ≥۲ کلمه) خودکار دوخطی می‌شود (`text.wrap_name` + شکل‌دهی چندخطی). قیدهای `max_chars` قالب‌ها روی طولانی‌ترین خط‌اند.
- نتایج deterministic: seed از `name|slogan|page`. تنوع با چرخهٔ شافل‌شدهٔ (قالب، خانوادهٔ فونت، پالت).
- تست‌ها فونت تستی کوچک (زیرمجموعهٔ Vazirmatn، OFL) داخل `logos/tests/fixtures/fonts` دارند؛ `test_real_fonts.py` فقط اگر `assets/fonts` پر باشد اجرا می‌شود (در CI قبلش `fetch_fonts.py`).

## 4) نقشهٔ فایل‌ها
- `manage.py` · `requirements.txt` · `.gitignore` · `README.md` · `CHANGELOG.md`
- `config/settings.py` (شامل `LOGO_FONT_DIRS`) · `urls.py` · `version.py` (تنها منبع نسخه) · `wsgi.py` `asgi.py`
- `core/` پوسته: `i18n.py` · `themes.py` · `views.py` (تعویض زبان/health/خطاها) · `middleware/{language,security}.py` · `context_processors.py` · `templatetags/i18n_tags.py` · `locales/{fa,ckb,en}.json` (۶۰ کلید) · `tests/` (۴۰ تست)
- `logos/text.py` پاک‌سازی، جهت، bidi ساده، `wrap_name` · `fonts.py` کاتالوگ/پوشش/انتخاب · `shaping.py` HarfBuzz → path (چندخطی) · `palettes.py` ۲۸ پالت + contrast · `svg.py` Scene/compose · `generator.py` LogoSpec/render/generate
- `logos/layouts/` `__init__.py` (رجیستری) · `context.py` · `basic.py` (wordmark, stacked, rules, dot_accent, two_line) · `shapes.py` (pill, badge_circle, frame, banner, corners) · `lockups.py` (underline, monogram_left, monogram_top, split_bar)
- `logos/views.py` + `urls.py`: `/` (فرم + شبکه) و `/logo.svg` · `logos/tests/` (۷۳ تست + `fixtures/fonts`)
- `templates/base.html`, `partials/`, `logos/home.html`, `404.html`, `500.html`
- `static/css/{tokens,base,components}.css` · `static/js/{theme-init,app}.js` · `static/ui/fonts/vazirmatn.woff2` · `static/img/favicon.svg`
- `scripts/run.sh` / `run.ps1` (run|test|check|fonts) · `scripts/fetch_fonts.py` · `.github/workflows/ci.yml`
- `docs/PROJECT_STATE.md` · `docs/Manual.html` (۱۷ بخش)

## 5) مرحله‌ها
- ✅ ۱ اسکلت، i18n، ۵ تم، تست و CI، مستندات (0.1.0)
- ✅ ۲ موتور لوگو (0.2.0)
- ⏳ ۳ نماد (Lucide)، شکل‌ها، قاب‌ها، ترکیب نماد+متن  ← بعدی
- ⏳ ۴ مدیریت فونت کاربر (افزودن/حذف/اعتبارسنجی)
- ⏳ ۵ ویرایش و ترکیب، علاقه‌مندی ⭐، «مشابه این بساز»
- ⏳ ۶ خروجی‌ها (PNG/SVG/PDF/ICO/اندازه‌های اجتماعی/ZIP)
- ⏳ ۷ SQLite، تاریخچه، Backup/Restore
- ⏳ ۸ صفحهٔ عیب‌یابی و لاگ قابل کپی، دسترس‌پذیری
- ⏳ ۹ بستهٔ .deb/AppImage با Actions

## 6) باگ‌ها و بدهی‌های شناخته‌شده
- ظاهر UI روی مرورگر واقعی **تست نشده**؛ ولی SVG لوگوها را با cairosvg رندر و بصری بازبینی کردم (لاتین، فارسی، سورانی، ترکیبی، نام بلند).
- `run.ps1` روی Windows و `ci.yml` (مرحلهٔ جدید دانلود فونت) روی GitHub واقعی اجرا نشده‌اند.
- ترجمهٔ سۆرانی بازبینی بومی نشده (کلیدهای جدید: نام ۱۴ قالب، پیام‌ها).
- کیفیت طراحی ذهنی است: منتظر بازخورد کاربر دربارهٔ قالب‌های ضعیف/محبوب (برچسب قالب+فونت زیر هر کارت).
- bidi ساده است (شکستن به قطعه‌های راست‌به‌چپ/چپ‌به‌راست)؛ متن بسیار پیچیده ممکن است ترتیب دلخواه نگیرد.
- نام بلند تک‌کلمه‌ای (بدون فاصله) شکسته نمی‌شود و ریز می‌شود.
- شعار با حرف بدون فونت بی‌صدا حذف می‌شود (عمداً؛ ممکن است کاربر متوجه نشود).
- `dot_accent` برای نام دوخطی به `wordmark` برمی‌گردد.
- بررسی پوشش سورانی/فارسی فونت‌ها اکنون per-file است (در `fonts.py`)؛ ولی فونت‌های لاتین-محور (Poppins…) برای متن فارسی بی‌استفاده‌اند (درست).
- کاتالوگ فونت فقط در شروع پروسه و با `clear_catalog_cache()` تازه می‌شود (مرحلهٔ ۴ باید هنگام افزودن/حذف فونت صدایش کند).
- ظرفیت کش رندر: `lru_cache(512)`؛ مرحلهٔ ۶ ممکن است کش دیگری برای PNG بخواهد.
- `check --deploy` سه هشدار HTTPS (عمداً).

## 7) سؤال‌های باز / منتظر کاربر
- ⏸ نتیجهٔ چک‌لیست تست 0.2.0 (Manual بخش «چه چیزی جدید است»)، به‌ویژه: کدام قالب‌ها ضعیف/محبوب‌اند.
- ⏸ بازبینی بومی متن سۆرانی.
- ❓ هیچ سؤال فنی دیگری باز نیست.

## 8) قدم بعدی دقیق
بعد از تأیید تست‌ها، در چت جدید بنویس: «ZIP پیوست است. مرحلهٔ ۳ (نمادها و ترکیب) را شروع کن.» (قبل از آن، سؤال‌های مرحلهٔ ۳ پرسیده می‌شود: Lucide، شکل‌های هندسی، قاب‌ها).

## 9) CHANGELOG کوتاه
- 0.2.0 (2026-12-19): مرحلهٔ ۲ — موتور لوگو (۱۴ قالب، ۲۸ پالت، HarfBuzz، پوشش فونت، نام بلند دوخطی، `/logo.svg`، شبکهٔ نتایج)، ۱۱۳ تست، مرحلهٔ فونت در CI.
- 0.1.0 (2026-12-19): مرحلهٔ ۱ — اسکلت Django، i18n سه‌زبانه، ۵ تم، CSP، اسکریپت‌های اجرا و فونت، ۳۹ تست، CI، مستندات.
