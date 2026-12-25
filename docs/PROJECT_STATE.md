# PROJECT_STATE — Logo Maker (لوگوساز)

> این فایل «حافظهٔ پروژه» است. در چت جدید ZIP را بده و بنویس: «ادامه بده». اگر Manual.html را باز می‌کنی: ده خط اولش فونت base64 است، آن را چاپ نکن.

## 1) خلاصه
- برنامهٔ محلی ساخت لوگو از **متن** (نام برند + شعار اختیاری): ده‌ها طرح شیک، SVG، خروجی بدون پس‌زمینه و با پس‌زمینه. بدون عکس، بدون AI/API.
- نسخهٔ فعلی: **0.6.0** · مرحلهٔ ۶ از ۹ (بخش مستندات Manual مانده) · تاریخ: 2026-12-25
- وضعیت: موتور لوگو + نماد + مدیریت فونت + **ویرایشگر، علاقه‌مندی‌ها (SQLite)، «مشابه»، ترکیب دو طرح، رنگ دلخواه** آماده. خروجی‌گیری (دانلود)، پروژه/تاریخچه/Backup، عیب‌یابی داخل برنامه و بستهٔ نصبی هنوز نیست.

## 2) پلتفرم، زبان، فناوری، ترجیحات
- پلتفرم هدف: Linux (Ubuntu 26 اولویت)؛ Windows 11 فقط برای توسعه. بدون اندروید (و هرگز Android Studio).
- زبان‌های برنامه: fa (rtl)، ckb سۆرانی (rtl)، en (ltr). متن فقط در `core/locales/*.json`.
- فناوری: Python 3.12+، Django 5.2–6.0، SQLite، HTML/CSS/JS ساده. وابستگی‌ها: Django، whitenoise، uharfbuzz، fonttools، brotli (WOFF2) (بدون Chromium/cairo در زمان اجرا).
- مخزن: ریپوی **خصوصی** GitHub. دستورها: bash اول، سپس PowerShell.
- ترجیحات کاربر: صحبت فارسی؛ کد و کامنت و docstring انگلیسی؛ هر پیام فقط یک مرحله؛ ZIP کامل `Logo-Maker-vX.Y.Z.zip`؛ حدس نزن، سؤال کوتاه بپرس؛ ریشه‌یابی نه وصله.
- ورودی‌ها: فقط متن (+ انتخابگر «حالت نماد» و «دستهٔ نماد»). SVG فقط برای ساخت/خروجی (نه آپلود). فونت ~۳۰ عدد + قابلیت افزودن فونت کاربر. نماد: Lucide (MIT) + شکل‌های هندسی. خروجی: PNG شفاف، PNG با پس‌زمینه، SVG، PDF، ICO/favicon، اندازه‌های شبکه‌های اجتماعی.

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
- ویرایش/علاقه‌مندی (مرحلهٔ ۵): فرم GET بدون حالت سمت سرور (`/edit/` با پارامترهای spec + `family/weight` + `c_<role>`)؛ رنگ دلخواه = `palette=custom` + `colors=bg-ink-primary-secondary-accent` (hex شش‌رقمی؛ hex↔HSL اعشاری برای رفت‌وبرگشت دقیق؛ `on_primary` خودکار سفید/تیره)؛ علاقه‌مندی در SQLite (`logos.models.Favorite`: key=sha1(متن+spec)، params=JSON، سقف ۵۰۰) با ستارهٔ fetch+CSRF؛ `generate(lock=...)` برای «مشابه» (قفل layout/family/palette/symbol)؛ `hybrids(a,b)` ۵ گروه ویژگی (layout, type, colors, symbol, look) تا ۳۰ ترکیب با نرمال‌سازی (قالب نمادی ↔ نماد قرضی، icon-only، عربی‌خط بدون case).
- فونت کاربر: `data/user_fonts/<slug>/` (کلید کاتالوگ `user/<slug>/<file>`، خانوادهٔ `user-<slug>`، `meta.json` شامل label/allow_slogan/hash/warning)؛ وضعیت خاموش/روشن `data/fonts_state.json` (id خانواده؛ فونت خاموش فقط از `usable_families` و تولید حذف می‌شود، `get(key)` همچنان کار می‌کند). نام فایل آپلودی هرگز استفاده نمی‌شود (slug + sha256[:10]). WOFF/WOFF2 → TTF/OTF با fontTools+brotli. فونت کاربر پیش‌فرض `display_only` (شعار با companion؛ آخرین چاره خود فونت نام).
- نماد: آیکون Lucide (۲۴۴، ISC، داخل `logos/data/icons.json`، ساخته با `scripts/dev/build_icons.py`) یا شکل انتزاعی (`marks.py`)، با قاب (`frames.py`) و سبک خطی/دوتُن/توپر. نمادِ هم‌معنا: `data/concepts.json` (۵۱ مفهوم fa/ckb/en) + تگ‌های Lucide؛ ۷۰٪ انتخاب‌ها از ۶ آیکون مرتبط‌تر (بدون AI).
- دروازهٔ کیفیت `generator.passes_quality`: نام ≥۳۰px، شعار ≥۱۲px روی بوم ۸۰۰×۶۰۰ و نسبت ابعاد معقول؛ بدشکل‌ها قبل از نمایش حذف می‌شوند. SVGها هنگام `generate` در کش LRU می‌روند.
- `LogoSpec` (layout, font, weight, palette, bg, seed, case, tracking, symbol, frame, sstyle) کوچک و hashable است و در URL می‌رود؛ هر طرح قابل بازسازی دقیق است (پایهٔ مراحل ۵ و ۷). Layout ها فقط `Context → Scene` هستند و با `@layout` ثبت می‌شوند.
- نام بلند (>۲۰ نویسه، ≥۲ کلمه) خودکار دوخطی می‌شود (`text.wrap_name` + شکل‌دهی چندخطی). قیدهای `max_chars` قالب‌ها روی طولانی‌ترین خط‌اند.
- نتایج deterministic: seed از `name|slogan|page`. تنوع با چرخهٔ شافل‌شدهٔ (قالب، خانوادهٔ فونت، پالت).
- تست‌ها فونت تستی کوچک (زیرمجموعهٔ Vazirmatn، OFL) داخل `logos/tests/fixtures/fonts` دارند؛ `test_real_fonts.py` فقط اگر `assets/fonts` پر باشد اجرا می‌شود (در CI قبلش `fetch_fonts.py`).

## 4) نقشهٔ فایل‌ها
- `manage.py` · `requirements.txt` · `.gitignore` · `README.md` · `CHANGELOG.md`
- `config/settings.py` (شامل `LOGO_FONT_DIRS`) · `urls.py` · `version.py` (تنها منبع نسخه) · `wsgi.py` `asgi.py`
- `core/` پوسته: `i18n.py` · `themes.py` · `views.py` · `middleware/{language,security}.py` · `context_processors.py` · `templatetags/i18n_tags.py` · `locales/{fa,ckb,en}.json` (۲۳۱ کلید) · `tests/` (۳۹ تست)
- `logos/text.py` (bidi: ارقام run چپ‌به‌راست جدا؛ قاعدهٔ N2 برای فاصله‌ها) · `fonts.py` (Catalog با origin/disabled/meta) · `userfonts.py` (add/delete/toggle/validate) · `previews.py` · `font_views.py` (`/fonts/`، upload/delete/toggle/preview.svg) · `shaping.py` (HarfBuzz→path، چندخطی) · `palettes.py` (۲۸ + custom/from_hex/resolve/contrast_warnings) · `svg.py` (Scene، icon، merge، compose) · `generator.py` (LogoSpec، build_scene، render، generate، quality gate، `_SvgCache`)
- `logos/models.py` + `migrations/0001_initial.py` (Favorite) · `favorites.py` (toggle/starred_keys/load_spec) · `tiles.py` (make_tile(s)) · `editor.py` (parse + build_options) · `studio_views.py` (edit, similar, combine, favorites_page, favorite_toggle, favorite_remove)
- `logos/icons.py` (کتابخانه + `relevant()`) · `frames.py` (۹ قاب + `glyph_box`) · `marks.py` (۱۶ شکل) · `symbols.py` (`SymbolPlan`: draw با `ink/opacity/bare`)
- `logos/layouts/` `__init__.py` (رجیستری، `needs_symbol`) · `context.py` · `basic.py` · `shapes.py` · `lockups.py` · `symbols.py` (symbol_left/top/divider/emblem/stamp/behind)
- `logos/data/` `icons.json` · `concepts.json` · `LICENSE-lucide.txt`
- `logos/views.py` + `urls.py`: `/` (فرم+شبکه، پارامترهای `name slogan p symbols category`) و `/logo.svg` · `logos/tests/` (۲۶۹ تست + `fixtures/fonts`)
- `templates/base.html`, `partials/{header,footer,font_card,logo_tile}.html`, `logos/{home,fonts,edit,similar,favorites,combine}.html`, `404.html`, `500.html`
- `static/css/{tokens,base,components}.css` · `static/js/{theme-init,app}.js` · `static/ui/fonts/vazirmatn.woff2` · `static/img/favicon.svg`
- `scripts/run.sh` / `run.ps1` · `scripts/fetch_fonts.py` · `scripts/dev/build_icons.py` · `.github/workflows/ci.yml` (بدون تغییر در این نسخه)
- `docs/PROJECT_STATE.md` · `docs/Manual.html` (۱۹ بخش)

## 5) مرحله‌ها
- ✅ ۱ اسکلت، i18n، ۵ تم، تست و CI، مستندات (0.1.0)
- ✅ ۲ موتور لوگو (0.2.0)
- ✅ ۳ نماد، قاب، شکل انتزاعی، ترکیب نماد+متن (0.3.0)
- ✅ ۴ مدیریت فونت: افزودن/اعتبارسنجی/حذف/خاموش‌روشن/پیش‌نمایش، «فقط فونت‌های من» (0.4.0)
- ✅ ۵ ویرایشگر، علاقه‌مندی ⭐ (ماندگار)، «مشابه این بساز»، ترکیب دو طرح، رنگ دلخواه (0.5.0)
- ✅ ۶ خروجی‌ها (`logos/export.py`، `/export/?...&fmt=svg|png|pdf|ico|zip`، دکمه‌ها در ویرایشگر) — با cairosvg (نیازمند libcairo2)
- ⏳ ۷ SQLite، تاریخچه، Backup/Restore
- ⏳ ۸ صفحهٔ عیب‌یابی و لاگ قابل کپی، دسترس‌پذیری
- ⏳ ۹ بستهٔ .deb/AppImage با Actions

## 6) باگ‌ها و بدهی‌های شناخته‌شده
- ظاهر UI (شبکه، سه انتخابگر، فونت‌ها، **ویرایشگر**، علاقه‌مندی‌ها، سربرگ با دو لینک در ۳۶۰px) روی مرورگر واقعی **تست نشده**؛ دکمهٔ ستاره (fetch+CSRF)، ارسال خودکار ویرایشگر و انتخاب دو مورد برای ترکیب فقط با HTTP/فرم تست شده‌اند، نه در مرورگر؛ SVG لوگوها با cairosvg رندر و بصری بازبینی شدند (لاتین، فارسی، سورانی، ترکیبی، نام بلند، نماد، شکل انتزاعی).
- `run.ps1` روی Windows و `ci.yml` روی GitHub واقعی اجرا نشده‌اند.
- ترجمهٔ سۆرانی بازبینی بومی نشده (کلیدهای جدید: دسته‌ها، حالت‌های نماد، ۶ قالب).
- کیفیت طراحی ذهنی است؛ منتظر بازخورد دربارهٔ قالب‌های ضعیف/محبوب (برچسب «قالب · فونت · نماد» زیر کارت).
- دیکشنری مفهوم (۵۱ مفهوم) ناقص است؛ واژه‌های بی‌پوشش نمادِ تصادفی می‌گیرند. توسعه: فقط `concepts.json` (+ تست‌ها خودکار نام آیکون‌ها را کنترل می‌کنند).
- ۳۰٪ نمادها عمداً تصادفی‌اند (تنوع)؛ ممکن است کاربر بی‌ربط ببیند.
- آیکون‌های بدون شکل بسته در «دوتُن» بی‌اثرند (خودکار به «خطی» برمی‌گردد). ۹۹ از ۲۴۴ آیکون `fd` خالی دارند.
- آپلود نماد/SVG دلخواه کاربر پیاده نشده (تصمیم: فعلاً فقط فهرست منتخب).
- bidi ساده است؛ نام بلند تک‌کلمه‌ای شکسته نمی‌شود؛ شعار با حرف بدون فونت بی‌صدا حذف می‌شود.
- `dot_accent` برای نام دوخطی به `wordmark` برمی‌گردد. `symbol_stamp` فقط نام ≤۱۶ نویسه.
- کاتالوگ فونت درون‌پروسه کش می‌شود؛ افزودن/حذف/خاموش‌کردن از UI کش را پاک می‌کند، ولی تغییر دستی فایل‌ها نیاز به ری‌استارت دارد.
- فونت WOFF2 که از TTF موجود تبدیل شده «تکراری» تشخیص داده نمی‌شود (هش بعد از تبدیل متفاوت است).
- فونت‌های تک‌فایلی `.ttc` پذیرفته نمی‌شوند (عمداً).
- فایل فونت یک قالب باینری پیچیده است؛ پارس با fontTools/HarfBuzz روی فایل ناموثق ریسک نظری دارد (برنامهٔ محلی تک‌کاربره).
- پیش‌نمایش‌ها تنبل بارگذاری می‌شوند؛ با فونت‌های بسیار سنگین ممکن است کند باشد.
- کش رندر (`_SvgCache`، ۱۰۲۴) در حافظهٔ پروسه است؛ با ری‌استارت پاک می‌شود (مشکلی نیست، دوباره ساخته می‌شود).
- `check --deploy` سه هشدار HTTPS (عمداً).

- ستاره به JS نیاز دارد (بدون JS کار نمی‌کند). ویرایشگر بدون JS با دکمهٔ «اعمال» کار می‌کند.
- علاقه‌مندی‌ها فقط در `data/db.sqlite3`؛ تا مرحلهٔ ۷ پشتیبان یک‌فایلی نیست.
- هیبرید: فقط از علاقه‌مندی‌ها؛ متن از A؛ اگر والدین بدون نماد باشند حداکثر ۶ هیبرید.
- پیش‌نمایش ویرایشگر کل صفحه را با GET دوباره می‌سازد (≈۱۰۰ms)؛ برای فونت‌های بسیار سنگین ممکن است کندتر باشد.
- «seed» (تغییر جزئیات) فقط روی قالب‌هایی اثر دارد که تصادفی داخلی دارند.

## 7) سؤال‌های باز / منتظر کاربر
- ⏸ نتیجهٔ چک‌لیست تست 0.3.0 (Manual بخش «چه چیزی جدید است»)، به‌ویژه: نمادها به نام ربط دارند؟ کدام قالب‌ها ضعیف/محبوب‌اند؟
- ⏸ بازبینی بومی متن سۆرانی.
- ❓ هیچ سؤال فنی دیگری باز نیست.

## 8) قدم بعدی دقیق
1. تست کاربر: دکمه‌های دانلود در `/edit/`، به‌ویژه فارسی/سورانی در PNG و PDF و ظاهر اندازه‌های اجتماعی.
2. بدهی مرحلهٔ ۶: بخش خروجی در `docs/Manual.html`؛ انتخاب اندازهٔ PNG (الان ضلع بزرگ ۲۰۴۸).
3. سپس مرحلهٔ ۷ (تاریخچه، Backup/Restore).

## 9) CHANGELOG کوتاه
- 0.6.0 (2026-12-25): مرحلهٔ ۶ — دانلود SVG/PNG/PDF/ICO/ZIP و اندازه‌های اجتماعی.
- 0.5.0 (2026-12-19): مرحلهٔ ۵ — ویرایشگر کامل + رنگ دلخواه، علاقه‌مندی‌های ماندگار (SQLite)، «مشابه» با ۴ قفل، ترکیب دو طرح (هیبرید)، migrate خودکار، ۳۰۸ تست.
- 0.4.0 (2026-12-19): مرحلهٔ ۴ — صفحهٔ فونت‌ها (افزودن TTF/OTF/WOFF/WOFF2، اعتبارسنجی، پیش‌نمایش، حذف، خاموش/روشن)، «فقط فونت‌های من»، شعار با فونت شخصی، اصلاح جهت ارقام/فاصله در bidi، ۲۳۲ تست.
- 0.3.0 (2026-12-19): مرحلهٔ ۳ — ۲۴۴ آیکون Lucide، ۱۶ شکل انتزاعی، ۹ قاب، سبک‌های خطی/دوتُن/توپر، ۶ قالب ترکیبی (جمعاً ۲۰)، نمادِ هم‌معنا (fa/ckb/en)، انتخابگرهای فرم، دروازهٔ کیفیت، کش رندر، ۱۶۰ تست.
- 0.2.0 (2026-12-19): مرحلهٔ ۲ — موتور لوگو (۱۴ قالب، ۲۸ پالت، HarfBuzz، پوشش فونت، نام بلند دوخطی، `/logo.svg`، شبکهٔ نتایج)، ۱۱۳ تست، مرحلهٔ فونت در CI.
- 0.1.0 (2026-12-19): مرحلهٔ ۱ — اسکلت Django، i18n سه‌زبانه، ۵ تم، CSP، اسکریپت‌های اجرا و فونت، ۳۹ تست، CI، مستندات.
