# Changelog

Format: [SemVer](https://semver.org). Newest first.

## 0.3.0 - 2026-12-19
### Added
- Symbols: 244 curated Lucide icons (ISC) in 14 categories, 16 generated abstract marks, 9 frames, line/duotone/solid styles.
- 6 new symbol layouts (symbol_left, symbol_top, symbol_divider, symbol_emblem, symbol_stamp, symbol_behind): 20 layouts total.
- Related-symbol matching from brand words in Persian, Sorani and English (51-concept dictionary + Lucide tags).
- Form controls: symbol mode (mixed / symbol only / text only) and symbol category.
- Quality gate that drops logos with tiny names/slogans or extreme proportions; SVG render cache.
- 47 new tests (160 total). `scripts/dev/build_icons.py` regenerates the icon data.
### Changed
- Monogram layouts use all 9 frames. Wrapped (two-line) names no longer use the dot-accent layout.
- Locale catalogs grew to 87 keys.

## 0.2.0 - 2026-12-19
### Added
- Logo engine (`logos` app): text to SVG outlines via HarfBuzz (Persian, Sorani, Latin, mixed).
- 14 layouts, 28 contrast-checked palettes, per-file font coverage filter, diverse deterministic batches.
- Automatic two-line wrapping for long names; multi-line shaping.
- `/logo.svg` endpoint with strict validation; results grid with empty, loading and error states.
- 74 new tests (113 total), tiny fixture fonts, real-font integration test, font download step in CI.
### Changed
- Home page form is live; version badge simplified; i18n catalogs grew to 60 keys.
- `requirements.txt`: added `uharfbuzz` and `fonttools`.

## 0.1.0 - 2026-12-19
### Added
- Django skeleton (modular, no sessions/auth/admin), SQLite configured.
- JSON-based i18n: Persian (fa), Sorani Kurdish (ckb), English (en); automatic RTL/LTR.
- Five themes (3 light, 1 calm dark, 1 custom) from central HSL tokens; WCAG contrast tests.
- Mobile-first home page with empty state; translated 404/500 pages.
- Strict Content-Security-Policy and security headers; auto-generated local secret key.
- `scripts/run.sh`, `scripts/run.ps1`, `scripts/fetch_fonts.py` (30 open-license fonts).
- 39 unit tests and GitHub Actions CI with report.
- `docs/PROJECT_STATE.md` and `docs/Manual.html`.
