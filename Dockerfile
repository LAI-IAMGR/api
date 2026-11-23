# syntax=docker/dockerfile:1

# --- build stage: install the locked dependencies into /app/.venv with uv ---
FROM python:3.13-slim AS builder

COPY --from=ghcr.io/astral-sh/uv:0.12.20 /uv /bin/uv

# compile .pyc now so the container does not do it on every start; copy instead of hardlink because the
# uv cache is a separate mount; use the image's Python instead of letting uv download another one
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=0

WORKDIR /app

# dependencies first, in their own layer: it is only rebuilt when pyproject.toml or uv.lock change,
# not on every code edit
RUN --mount=type=cache,target=/root/.cache/uv \
    --mount=type=bind,source=uv.lock,target=uv.lock \
    --mount=type=bind,source=pyproject.toml,target=pyproject.toml \
    uv sync --locked --no-install-project --no-dev

COPY . /app


# --- runtime stage: only Python, the venv and the code; uv stays behind in the build stage ---
FROM python:3.13-slim

# run as an unprivileged user so a bug in the app cannot write to the system
RUN useradd --create-home --uid 1000 app

WORKDIR /app
COPY --from=builder --chown=app:app /app /app

# the venv's python and fastapi come first, so no "uv run" is needed
ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONUNBUFFERED=1

USER app

EXPOSE 8000

# shell form so $PORT is read at start: hosts like Railway choose the port, locally it falls back to 8000;
# exec makes fastapi PID 1, so it gets docker's stop signal and shuts down cleanly
CMD ["sh", "-c", "exec fastapi run app/main.py --host 0.0.0.0 --port ${PORT:-8000}"]
