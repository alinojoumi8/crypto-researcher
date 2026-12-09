# Hardened Air-Gapped Deterministic Runtime Image (Gates V3.1, V3.3)
# Used by both `data-proxy` (egress + internal) and `sandbox` (--network=internal, :ro vault, zero API keys).
FROM python:3.13-slim

RUN useradd --create-home --uid 10001 --shell /usr/sbin/nologin crux-sandbox \
    && mkdir -p /app /vault /out \
    && chown -R crux-sandbox:crux-sandbox /app /out

WORKDIR /app
COPY pyproject.toml ./
COPY research/00-EXECUTIVE-RECOMMENDATION.md ./research/00-EXECUTIVE-RECOMMENDATION.md
COPY src ./src

RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir .

USER crux-sandbox
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    CRUX_SANDBOX_MODE=1 \
    CRUX_VAULT_DIR=/vault \
    CRUX_OUT_DIR=/out

ENTRYPOINT ["python", "-m", "crux.verifiers.runner"]
