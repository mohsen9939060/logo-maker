# Changelog

Format: [SemVer](https://semver.org). Newest first.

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
