# Changelog

Format: [SemVer](https://semver.org). Newest first.

## 0.6.0 - 2026-12-25
### Added
- Downloads from the editor: SVG, PNG (also transparent), PDF, ICO, and a ZIP with social sizes.
- `CLAUDE.md` handoff file.
- `cairosvg` dependency (needs system libcairo2).

## 0.5.0 - 2026-12-19
### Added
- Logo editor (`/edit/`): layout, font and weight, letter case/spacing, palette or custom colors, background, symbol, frame and style, with live preview and contrast warnings.
- Custom palettes from five user colors (exact hex in the SVG; filled-shape text color chosen automatically).
- Persistent favorites (star on every tile) stored in SQLite; favorites page.
- "Make similar": lock layout, colors, font or symbol and vary the rest.
- Combine two favorites into up to 30 hybrids (layout, type, colors, symbol, symbol look from A or B).
- `Favorite` model and migration; `run.sh`/`run.ps1` now run `migrate`.
- 76 new tests (308 total) and an end-to-end check including persistence across a server restart.
### Changed
- Home tiles show star, edit and similar actions; the header has a Favorites link.

## 0.4.0 - 2026-12-19
### Added
- Fonts page (`/fonts/`): every font with a preview strip and Latin/Persian/Sorani badges.
- Add your own fonts (TTF, OTF, WOFF, WOFF2; WOFF is converted); validation of format, structure, usable letters, italic, duplicates and limits.
- Delete your fonts; turn any font family on or off (state in `data/fonts_state.json`).
- "Only my fonts" option on the home form; user fonts may be allowed for slogans; slogans fall back to the name font instead of being dropped.
- 72 new tests (232 total) including path-traversal, damaged-font and end-to-end upload cases.
### Fixed
- Numbers inside Persian text were drawn reversed (321 instead of 123); numbers are now their own left-to-right run and spaces follow Unicode rule N2.
### Changed
- `requirements.txt`: added `brotli` (WOFF2). Django's upload file-count guard raised to 100 (the app limits uploads to 20).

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
