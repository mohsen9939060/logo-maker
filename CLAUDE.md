# Start here (for Claude in a new chat)

1. Read `docs/PROJECT_STATE.md` fully. It is the project memory; its "next step" section says what to do.
2. Talk to the user in Persian. Code, comments and docstrings are in English.
3. One stage per message. Do not guess: ask a short question. Fix root causes, no patches.
4. Verify first: `pip install -r requirements.txt && python manage.py test`.
5. UI text lives only in `core/locales/{fa,ckb,en}.json` (same keys in all three). No inline script/style (CSP).
6. Before delivering: bump `config/version.py`; update `CHANGELOG.md`, `docs/PROJECT_STATE.md` and `docs/Manual.html`
   (its first lines hold a base64 font, never print them).
7. Deliver a full `Logo-Maker-vX.Y.Z.zip` without `.venv`, `data/`, `__pycache__`.
