FROM python:3.12-slim-bookworm

ARG MARG_INSTALL_OCR=0
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    MARG_DATA_DIR=/data \
    XDG_CACHE_HOME=/data/cache

WORKDIR /app

RUN --mount=type=cache,target=/var/cache/apt,sharing=locked \
    --mount=type=cache,target=/var/lib/apt/lists,sharing=locked \
    set -eu; \
    case "$MARG_INSTALL_OCR" in \
      0) pkgs="poppler-utils" ;; \
      1) pkgs="poppler-utils libgl1 libglib2.0-0 libgomp1" ;; \
      *) echo 'MARG_INSTALL_OCR must be 0 or 1' >&2; exit 1 ;; \
    esac; \
    apt-get update; \
    apt-get install -y --no-install-recommends $pkgs; \
    groupadd --gid 10001 marg; \
    useradd --uid 10001 --gid marg --create-home marg; \
    install -d -o marg -g marg /data /data/cache

COPY requirements.txt requirements-ocr.txt ./
RUN --mount=type=bind,from=ghcr.io/astral-sh/uv:latest,source=/uv,target=/usr/local/bin/uv \
    --mount=type=bind,source=deduplicate_packages.py,target=/tmp/deduplicate_packages.py \
    --mount=type=cache,target=/root/.cache/uv \
    set -eu; \
    export UV_SYSTEM_PYTHON=1 UV_LINK_MODE=copy; \
    case "$MARG_INSTALL_OCR" in \
      0) uv pip install -r requirements.txt ;; \
      1) uv pip install --index-url https://download.pytorch.org/whl/cpu torch torchvision; \
         uv pip freeze | grep -E '^(torch|torchvision)==' > /tmp/torch-constraints.txt; \
         uv pip install --extra-index-url https://download.pytorch.org/whl/cpu --index-strategy unsafe-best-match -c /tmp/torch-constraints.txt -r requirements-ocr.txt; \
         rm -f /tmp/torch-constraints.txt; \
         if uv pip list | grep -qi '^nvidia-'; then echo 'Unexpected NVIDIA CUDA packages installed' >&2; exit 1; fi ;; \
    esac; \
    python /tmp/deduplicate_packages.py

COPY marg ./marg
USER marg
EXPOSE 8000
CMD ["python", "-m", "uvicorn", "marg.api:app", "--host", "0.0.0.0", "--port", "8000"]
