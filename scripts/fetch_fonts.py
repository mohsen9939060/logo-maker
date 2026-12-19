#!/usr/bin/env python3
"""Download open-license fonts (OFL/Apache) from the google/fonts repository.

Uses `git sparse-checkout`, so no GitHub API and no rate limits.
Only the listed family folders are downloaded, not the whole repository.

Usage:
    python3 scripts/fetch_fonts.py            # download all fonts
    python3 scripts/fetch_fonts.py --list     # list families only
    python3 scripts/fetch_fonts.py --only vazirmatn lalezar

Requires: git and python3 (standard library only).
"""
import argparse
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = "https://github.com/google/fonts.git"
LICENSES = ("ofl", "apache")
DEST = Path(__file__).resolve().parent.parent / "assets" / "fonts"
EXTS = (".ttf", ".otf")
KEEP_NAMES = ("OFL.txt", "LICENSE.txt")

# Arabic-script capable families (fa + ckb), then Latin display families.
FONTS = [
    "vazirmatn", "notonaskharabic", "notokufiarabic", "notosansarabic",
    "notonastaliqurdu", "lalezar", "harmattan", "lateef", "scheherazadenew",
    "amiri", "cairo", "tajawal", "almarai", "changa", "elmessiri",
    "readexpro", "ibmplexsansarabic", "mada", "markazitext", "reemkufi",
    "rakkas", "baloobhaijaan2", "arefruqaa", "kufam", "rubik",
    "poppins", "montserrat", "playfairdisplay", "oswald", "bebasneue",
]


def run(cmd, cwd=None):
    """Run a command and abort with a readable message on failure."""
    result = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    if result.returncode != 0:
        sys.exit(f"Command failed: {' '.join(cmd)}\n{result.stderr.strip()}")
    return result.stdout


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--list", action="store_true", help="list families only")
    parser.add_argument("--only", nargs="+", help="download only these families")
    args = parser.parse_args()

    names = args.only or FONTS
    if args.list:
        print("\n".join(names))
        return
    if shutil.which("git") is None:
        sys.exit("git is not installed. Ubuntu: sudo apt install git")

    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp) / "fonts"
        print("Preparing sparse clone (small, no history)...")
        run(["git", "clone", "--depth", "1", "--filter=blob:none",
             "--sparse", REPO, str(repo)])
        paths = [f"{lic}/{n}" for n in names for lic in LICENSES]
        run(["git", "sparse-checkout", "set", "--no-cone", *[p + "/" for p in paths]],
            cwd=repo)

        missing = []
        for name in names:
            src = next((repo / l / name for l in LICENSES if (repo / l / name).is_dir()), None)
            if src is None:
                print(f"[FAIL] {name}: not found")
                missing.append(name)
                continue
            files = [f for f in src.iterdir()
                     if f.suffix.lower() in EXTS or f.name in KEEP_NAMES]
            target = DEST / name
            target.mkdir(parents=True, exist_ok=True)
            for f in files:
                shutil.copy2(f, target / f.name)
            fonts_n = sum(1 for f in files if f.suffix.lower() in EXTS)
            print(f"[ OK ] {name} ({src.parent.name}, {fonts_n} font files)")

    print(f"\nDone. Fonts in: {DEST}")
    if missing:
        print("Not found:", ", ".join(missing))
        sys.exit(1)


if __name__ == "__main__":
    main()
