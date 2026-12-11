#!/usr/bin/env bash
set -euo pipefail

DB_PATH="${DB_PATH:-/data/db.sqlite3}"
export DB_PATH

# Refuse to start with the database outside the mounted volume: it would live in
# the container's disposable layer and be lost on the next rebuild.
case "$DB_PATH" in
  /data/*) ;;
  *)
    echo "ERROR: DB_PATH must be under /data (got '$DB_PATH')." >&2
    exit 1
    ;;
esac

if [ ! -w "$(dirname "$DB_PATH")" ]; then
  echo "ERROR: $(dirname "$DB_PATH") is not writable by uid $(id -u)." >&2
  echo "       On the host: chown -R 10001:10001 <APP_DATA_DIR>/db <APP_DATA_DIR>/media" >&2
  exit 1
fi

case "$(printf '%s' "${DEBUG:-False}" | tr '[:upper:]' '[:lower:]')" in
  1|true|yes|on)
    echo "WARNING: DEBUG is on. Set DEBUG=False in .env for any public deployment." >&2
    ;;
esac

echo "Starting Cairo app (settings: ${DJANGO_SETTINGS_MODULE})"
echo "Database: ${DB_PATH}"
echo "Static root: ${STATIC_ROOT}"
echo "Media root:  ${MEDIA_ROOT}"

# Apply migrations (a restored backup that is already current is a no-op)
python manage.py migrate --noinput

# Collect static assets (including the frontend) into STATIC_ROOT
python manage.py collectstatic --noinput

# gthread workers: a slow photo download must not block API requests
exec gunicorn config.wsgi:application \
  --bind "0.0.0.0:${PORT:-8000}" \
  --workers "${WEB_CONCURRENCY:-3}" \
  --worker-class gthread \
  --threads "${GUNICORN_THREADS:-4}" \
  --timeout 60 \
  --worker-tmp-dir /dev/shm \
  --access-logfile - \
  --error-logfile -
