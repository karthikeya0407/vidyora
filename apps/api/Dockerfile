# The backend runs in Linux, the same way locally and in production.
FROM python:3.14-slim-trixie AS base
COPY --from=ghcr.io/astral-sh/uv:0.13.5 /uv /usr/local/bin/uv
ENV UV_PROJECT_ENVIRONMENT=/opt/venv \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never \
    PATH=/opt/venv/bin:$PATH \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1
RUN useradd --create-home --uid 10001 vidyora
WORKDIR /app
COPY pyproject.toml uv.lock ./

# Development: adds test tools. Source code is mounted by compose.yaml.
FROM base AS dev
RUN uv sync --locked --no-install-project
ENV PYTHONPATH=/app/src
COPY . .
USER vidyora
CMD ["uvicorn", "vidyora.main:app", "--host", "0.0.0.0", "--port", "8100", "--reload", "--reload-dir", "src"]

# Production: only what is needed to run.
FROM base AS production
# Compiled once here, so a small server starts much faster.
RUN uv sync --locked --no-dev --no-install-project --compile-bytecode
ENV PYTHONPATH=/app/src
COPY src ./src
COPY migrations ./migrations
COPY alembic.ini ./
RUN python -m compileall -q src
USER vidyora
# Hosts choose the port and say so in PORT. Visitors' addresses are kept out of the log.
CMD ["sh", "-c", "exec uvicorn vidyora.main:app --host 0.0.0.0 --port ${PORT:-8100} --no-access-log"]
