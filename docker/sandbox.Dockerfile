# Hardened Air-Gapped Deterministic Sandbox (Gate V3.3)
# Mounted with crux-vault/:ro and ephemeral /out only; zero API keys; --network=internal.
FROM python:3.12-slim

RUN useradd --create-home --uid 10001 --shell /usr/sbin/nologin crux-sandbox \
    && mkdir -p /app /vault /out \
    && chown -R crux-sandbox:crux-sandbox /app /out

WORKDIR /app
COPY pyproject.toml ./
COPY src ./src

RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir --no-deps -e . \
    && pip install --no-cache-dir pydantic httpx pyyaml duckdb

USER crux-sandbox
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    CRUX_SANDBOX_MODE=1 \
    CRUX_VAULT_DIR=/vault \
    CRUX_OUT_DIR=/out

ENTRYPOINT ["python", "-m", "crux.verifiers.runner"]
