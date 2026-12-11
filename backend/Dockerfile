FROM python:3.13-slim

COPY --from=ghcr.io/astral-sh/uv:0.11 /uv /bin/uv

# The virtualenv lives outside /app: in development Docker Compose
# bind-mounts the source over /app, which would otherwise hide it.
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PROJECT_ENVIRONMENT=/opt/venv \
    PATH="/opt/venv/bin:$PATH"

WORKDIR /app

# Dependencies first, from the lockfile — this layer is only rebuilt when
# pyproject.toml or uv.lock changes. --frozen fails the build if the lockfile
# is out of date instead of silently resolving something else.
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

COPY app ./app
RUN uv sync --frozen --no-dev --no-editable

# Tests and the rest of the project; in development the source is bind-mounted
# over /app by Docker Compose and uvicorn reloads on change.
COPY . .

# Run as an unprivileged user. /app/data is where the SQLite volume mounts;
# a fresh named volume takes over this directory's ownership.
RUN useradd --create-home --uid 1000 verbarium \
    && mkdir -p /app/data \
    && chown verbarium:verbarium /app/data
USER verbarium

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
