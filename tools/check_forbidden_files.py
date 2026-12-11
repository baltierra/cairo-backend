#!/usr/bin/env python3
"""Fail if files that must never be public are tracked or staged.

Usage:
    python tools/check_forbidden_files.py            # every tracked file
    python tools/check_forbidden_files.py FILE...    # only these (pre-commit)

Rules (keep in sync with the guardrails block in .gitignore):
  * no images, databases, dumps or archives, except images in assets/screenshots/
  * nothing under media/ or docs/
  * no .env files other than .env.example
  * no file larger than 1 MB
"""
import subprocess
import sys
from pathlib import Path

FORBIDDEN_SUFFIXES = (
    ".png", ".jpg", ".jpeg", ".gif", ".webp", ".tif", ".tiff", ".bmp", ".heic",
    ".sqlite3", ".sqlite3-wal", ".sqlite3-shm", ".sqlite", ".db",
    ".dump", ".tar", ".tgz", ".gz", ".zip",
)
IMAGE_SUFFIXES = FORBIDDEN_SUFFIXES[:9]
ALLOWED_IMAGE_DIR = "assets/screenshots/"
FORBIDDEN_PREFIXES = ("media/", "docs/")
MAX_BYTES = 1_000_000


def tracked_files():
    out = subprocess.run(
        ["git", "ls-files", "-z"], check=True, capture_output=True, text=True
    ).stdout
    return [f for f in out.split("\0") if f]


def problems_for(path: str):
    name = Path(path).name
    lower = path.lower()
    if path.startswith(FORBIDDEN_PREFIXES):
        yield "is under a forbidden folder (media/ or docs/)"
    if name == ".env" or name.endswith(".env") or (
        name.startswith(".env.") and name != ".env.example"
    ):
        yield "is an environment file"
    if lower.endswith(FORBIDDEN_SUFFIXES):
        is_image = lower.endswith(IMAGE_SUFFIXES)
        if not (is_image and path.startswith(ALLOWED_IMAGE_DIR)):
            yield "has a forbidden type (image, database, dump or archive)"
    p = Path(path)
    if p.is_file() and p.stat().st_size > MAX_BYTES:
        yield f"is larger than {MAX_BYTES // 1000} KB"


def main(argv):
    files = argv[1:] or tracked_files()
    failed = False
    for f in files:
        for reason in problems_for(f):
            print(f"FORBIDDEN: {f} {reason}")
            failed = True
    if failed:
        print("\nThis repository is public. Keep photos, databases, backups and "
              "secrets on the server only.")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
