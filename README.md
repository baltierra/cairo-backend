# Cairo African American Heritage Trail: web map and oral history archive

A public web map of historic sites in Cairo, Illinois, with an Oral History Archive.
It is run for The Cairo Historical Preservation Project, Inc. in partnership with the
University of Illinois Urbana-Champaign and Southern Illinois University Carbondale.

**Live demo:** https://cairo.baltierra.dev

<!-- Screenshots: add reviewed images under assets/screenshots/ (the only place images are allowed in this repo). -->

## What it does

- **Map and list views** of historic places, one pin per published place (Leaflet and OpenStreetMap tiles).
- **Place details:** dates, a short summary, history text, up to 10 photos, and linked events and people.
- **Oral History Archive:** pick an interviewee, watch the embedded YouTube interview, read a short biography.
- **Deep links** for printed signs and QR codes: `/?place=<id>` opens that place directly.
- **Feedback form** that emails the project team.
- **Content management** for non-technical editors: `/admin/` (full) and `/cms/` (members of the `Editors` group).
  Places can be hidden from the public with an "Is published" checkbox while content is being prepared.
- **JSON API** under `/api/v1/` (read for everyone, JWT-authenticated writes) with Swagger docs at `/api/docs/`.

## Tech stack

Python 3.12, Django 5.2, Django REST Framework (JWT via simplejwt, OpenAPI via drf-spectacular),
SQLite, gunicorn, WhiteNoise. The frontend is plain HTML, CSS and JavaScript (Leaflet and Bootstrap CSS
from CDNs), with no build step. Packaged as one Docker image; managed with Poetry.

## Architecture

One container serves everything. `frontend/` is collected into Django's static files and served by
WhiteNoise at `/static/`; `/` redirects to `/static/index.html`. The JavaScript calls the API on the
same origin, so no CORS setup is needed. Uploaded photos live in `MEDIA_ROOT` (served at `/media/`) and
the database is a single SQLite file in WAL mode. Interview videos are not stored: only their YouTube URLs.

```
browser -> reverse proxy (HTTPS) -> gunicorn -> Django (API, admin, static, media) -> SQLite file + photos folder
```

## Run it locally

Requires Python 3.12+ and [Poetry](https://python-poetry.org/) 2.x.

```bash
git clone https://github.com/baltierra/cairo-backend.git
cd cairo-backend
poetry install --no-root

# settings.py reads .env.local (not .env). Set SECRET_KEY to your own value.
cp .env.example .env.local

poetry run python manage.py migrate
poetry run python manage.py loaddata mock_data_with_links   # optional: 5 demo places
poetry run python manage.py createsuperuser
poetry run python manage.py runserver                       # http://127.0.0.1:8000
```

With `DEBUG=True` (the template default) `runserver` also serves the frontend directly.

## Configuration

All settings are environment variables; see `.env.example` for the full list and comments.
The important ones: `SECRET_KEY` (required), `DEBUG`, `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS`,
`DB_PATH`, and the `EMAIL_*` / `FEEDBACK_RECIPIENT` settings for the feedback form.

## Deploy with Docker Compose

`compose.yaml` expects an external Docker network named `proxy` and a reverse proxy (Traefik) that routes
the hostname to port 8000 using the labels in the file. The app never publishes a port itself.

1. Create the data folders and give them to the container user (UID 10001):
   ```bash
   mkdir -p <data dir>/db <data dir>/media
   sudo chown -R 10001:10001 <data dir>/db <data dir>/media
   ```
2. `cp .env.example .env`, then set `DEBUG=False`, a fresh `SECRET_KEY`, `ALLOWED_HOSTS`,
   `CSRF_TRUSTED_ORIGINS`, `APP_DATA_DIR=<data dir>` and the email settings. Never commit `.env`.
3. `docker compose up -d --build`, then `docker compose logs -f`.

On start the container applies migrations and collects static files. Update with
`git pull && docker compose up -d --build`.

**Backups.** The database runs in WAL mode, so never copy the file while the app runs.
`scripts/backup.sh` makes a consistent copy with SQLite's online-backup API (inside the container),
checks it with `PRAGMA integrity_check`, gzips it into `<data dir>/backups/db/` (14 days kept) and mirrors the
photos into `<data dir>/backups/media/` (it never deletes from the mirror). Run it by hand or from cron:

```bash
./scripts/backup.sh
```

To restore: stop the app (`docker compose stop`), gunzip a backup over `<data dir>/db/db.sqlite3`, delete any
`db.sqlite3-wal` and `db.sqlite3-shm` next to it, `chown` it to UID 10001 and start the app again.
Keep a copy of the backups somewhere other than the server's own disk.

## Content and data

The database and the photos are **not** in this repository. They belong to the project and stay on the server.
A guard script (`tools/check_forbidden_files.py`, run by CI and optionally by pre-commit) fails if photos,
databases, backups or `.env` files are ever committed.

## License

Code: BSD 3-Clause, see `LICENSE`. The license covers the code in this repository only, not the
heritage content (text, photos, interviews) shown on the live site.
