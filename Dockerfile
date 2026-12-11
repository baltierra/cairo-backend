# Cairo African American Heritage Trail: single-container image
# (Django + DRF API and the static frontend, served by gunicorn + WhiteNoise)
FROM python:3.12-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    POETRY_VERSION=2.1.1

WORKDIR /app

# System deps (Pillow, building wheels)
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    curl \
    libjpeg-dev \
    zlib1g-dev \
    libfreetype6-dev \
    && rm -rf /var/lib/apt/lists/*

# Poetry (only used at build time)
RUN curl -sSL https://install.python-poetry.org | python3 - \
    && ln -s /root/.local/bin/poetry /usr/local/bin/poetry

# Copy dependency files first for better cache use, then install runtime deps
# into the system Python (no virtualenv inside the image; dev tools excluded)
COPY pyproject.toml poetry.lock* /app/
RUN poetry config virtualenvs.create false \
    && poetry install --no-interaction --no-ansi --no-root --only main

# Now copy the rest of the project
COPY . /app

# Defaults. DB_PATH must stay under /data (the mounted volume); see docker-entrypoint.sh
ENV DJANGO_SETTINGS_MODULE=config.settings \
    PYTHONPATH=/app \
    PORT=8000 \
    DB_PATH=/data/db.sqlite3 \
    STATIC_ROOT=/app/staticfiles \
    MEDIA_ROOT=/app/media

# Non-root runtime user. The UID is fixed so the host folders that are mounted
# at /data and /app/media can be chowned to it (chown 10001:10001).
RUN groupadd --gid 10001 app \
    && useradd --uid 10001 --gid 10001 --create-home app \
    && mkdir -p /data /app/media /app/staticfiles \
    && chown -R app:app /data /app/media /app/staticfiles

COPY docker-entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh

USER app
EXPOSE 8000
ENTRYPOINT ["/entrypoint.sh"]
