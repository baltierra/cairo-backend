#!/usr/bin/env bash
# Back up the Cairo SQLite database (online backup API, safe while the app runs)
# and the uploaded photos. Run it on the server from cron or by hand.
#
#   scripts/backup.sh
#
# Reads APP_DATA_DIR from the .env file next to compose.yaml (values are never printed).
# Writes to $APP_DATA_DIR/backups/db (kept 14 days) and $APP_DATA_DIR/backups/media (mirror, never deletes).
set -euo pipefail

cd "$(dirname "$0")/.."

APP_DATA_DIR="$(grep -E '^APP_DATA_DIR=' .env | tail -n1 | cut -d= -f2- | tr -d '"'"'"' ')"
if [ -z "$APP_DATA_DIR" ] || [ ! -d "$APP_DATA_DIR" ]; then
  echo "APP_DATA_DIR is missing in .env or is not a directory" >&2
  exit 1
fi

KEEP_DAYS="${KEEP_DAYS:-14}"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
DB_DIR="$APP_DATA_DIR/backups/db"
MEDIA_DIR="$APP_DATA_DIR/backups/media"
mkdir -p "$DB_DIR" "$MEDIA_DIR"

echo "[$STAMP] database backup"
TMP="$DB_DIR/.partial_$STAMP.sqlite3"
trap 'rm -f "$TMP"' EXIT

# The backup is made inside the container with SQLite's online-backup API and
# streamed to the host through stdout, so no extra mount is needed.
docker compose exec -T web python - > "$TMP" <<'PY'
import os, sqlite3, sys, tempfile

src_path = os.environ.get("DB_PATH", "/data/db.sqlite3")
fd, tmp_path = tempfile.mkstemp(suffix=".sqlite3")
os.close(fd)
src = sqlite3.connect(src_path, timeout=30)
dst = sqlite3.connect(tmp_path)
src.backup(dst)
result = dst.execute("PRAGMA integrity_check").fetchone()[0]
dst.close()
src.close()
if result != "ok":
    sys.stderr.write("integrity_check failed: %s\n" % result)
    sys.exit(2)
with open(tmp_path, "rb") as f:
    while True:
        chunk = f.read(1 << 20)
        if not chunk:
            break
        sys.stdout.buffer.write(chunk)
os.remove(tmp_path)
PY

if [ ! -s "$TMP" ]; then
  echo "database backup is empty, aborting" >&2
  exit 1
fi
gzip -c "$TMP" > "$DB_DIR/db_$STAMP.sqlite3.gz"
rm -f "$TMP"
echo "  wrote $DB_DIR/db_$STAMP.sqlite3.gz ($(du -h "$DB_DIR/db_$STAMP.sqlite3.gz" | cut -f1))"

find "$DB_DIR" -name 'db_*.sqlite3.gz' -mtime +"$KEEP_DAYS" -delete

echo "media mirror"
if command -v rsync >/dev/null 2>&1; then
  rsync -a "$APP_DATA_DIR/media/" "$MEDIA_DIR/"
else
  cp -a -n "$APP_DATA_DIR/media/." "$MEDIA_DIR/"
fi
echo "  $(find "$MEDIA_DIR" -type f | wc -l) files, $(du -sh "$MEDIA_DIR" | cut -f1)"
echo "done"
