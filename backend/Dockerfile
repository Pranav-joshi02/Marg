FROM python:3.12-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    MARG_DATA_DIR=/data \
    XDG_CACHE_HOME=/data/cache

WORKDIR /app

RUN --mount=type=cache,target=/var/cache/apt,sharing=locked \
    --mount=type=cache,target=/var/lib/apt/lists,sharing=locked \
    set -eu; \
    apt-get update; \
    apt-get install -y --no-install-recommends poppler-utils tesseract-ocr tesseract-ocr-eng; \
    groupadd --gid 10001 marg; \
    useradd --uid 10001 --gid marg --create-home marg; \
    install -d -o marg -g marg /data /data/cache

COPY requirements.txt ./
RUN --mount=type=bind,from=ghcr.io/astral-sh/uv:latest,source=/uv,target=/usr/local/bin/uv \
    --mount=type=cache,target=/root/.cache/uv \
    UV_SYSTEM_PYTHON=1 UV_LINK_MODE=copy uv pip install -r requirements.txt

COPY marg ./marg
USER marg
EXPOSE 8000
CMD ["python", "-m", "uvicorn", "marg.api:app", "--host", "0.0.0.0", "--port", "8000"]
