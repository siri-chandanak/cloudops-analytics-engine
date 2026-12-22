FROM python:3.13-slim AS builder

WORKDIR /build

RUN python -m venv /opt/venv

ENV PATH="/opt/venv/bin:$PATH"

COPY pyproject.toml README.md ./
COPY cloudops_analytics_engine/ ./cloudops_analytics_engine/

RUN python -m pip install --no-cache-dir --upgrade pip \
    && python -m pip install --no-cache-dir .


FROM python:3.13-slim AS runtime

ENV PATH="/opt/venv/bin:$PATH" \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    MPLCONFIGDIR=/tmp/matplotlib

RUN groupadd --gid 10001 cloudops \
    && useradd --uid 10001 --gid 10001 \
        --create-home cloudops \
    && mkdir -p /app/output /tmp/matplotlib \
    && chown -R cloudops:cloudops /app /tmp/matplotlib

COPY --from=builder /opt/venv /opt/venv

WORKDIR /app

# Copy migration files into the runtime stage
COPY alembic.ini /app/alembic.ini
COPY migrations/ /app/migrations/

USER cloudops

CMD ["cloudops-analytics-engine", "--help"]