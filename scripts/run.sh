#!/usr/bin/env bash
# Logo Maker helper for Ubuntu/Debian.
#   ./scripts/run.sh            start the app on http://127.0.0.1:8000
#   ./scripts/run.sh test       run the unit tests
#   ./scripts/run.sh fonts      download the open-license fonts
#   ./scripts/run.sh check      Django system check
# Environment: PORT (default 8000), LOGO_MAKER_DEBUG=1 for debug mode.
set -euo pipefail

cd "$(dirname "$0")/.."
PORT="${PORT:-8000}"
CMD="${1:-run}"

# 1) Create the virtual environment on first run.
if [ ! -d .venv ]; then
  echo "[setup] creating virtual environment (.venv)"
  python3 -m venv .venv || {
    echo "[error] venv failed. Install it with: sudo apt install python3-venv" >&2
    exit 1
  }
fi
# shellcheck disable=SC1091
. .venv/bin/activate

# 2) Install dependencies only when requirements.txt changed (works offline afterwards).
STAMP=".venv/.requirements.sha256"
CURRENT="$(sha256sum requirements.txt | cut -d' ' -f1)"
if [ ! -f "$STAMP" ] || [ "$(cat "$STAMP")" != "$CURRENT" ]; then
  echo "[setup] installing dependencies"
  pip install --quiet --upgrade pip
  pip install --quiet -r requirements.txt
  echo "$CURRENT" > "$STAMP"
fi

# 3) Run the requested command.
case "$CMD" in
  run)
    python manage.py check
    python manage.py migrate --noinput --verbosity 0
    if ! find assets/fonts -type f \( -name '*.ttf' -o -name '*.otf' \) 2>/dev/null | grep -q .; then
      echo "[hint] no fonts yet: run ./scripts/run.sh fonts once, then reload the page"
    fi
    echo "[run] open http://127.0.0.1:${PORT}  (Ctrl+C to stop)"
    exec python manage.py runserver "127.0.0.1:${PORT}"
    ;;
  test)  exec python manage.py test -v 2 ;;
  check) exec python manage.py check ;;
  fonts) exec python scripts/fetch_fonts.py "${@:2}" ;;
  *)
    echo "Usage: $0 [run|test|check|fonts]" >&2
    exit 2
    ;;
esac
