# Hardened Production Multi-Stage Image for GraphShield v4.0
FROM python:3.12-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    GRAPHSHIELD_ENV=production \
    GRAPHSHIELD_HOST=0.0.0.0 \
    GRAPHSHIELD_PORT=5000 \
    GRAPHSHIELD_DB_PATH=/app/data/graphshield_state.db

WORKDIR /app

# Create non-root service account
RUN groupadd --system graphshield && useradd --system --gid graphshield --create-home graphshield

COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir Flask pydantic cryptography numpy scikit-learn gunicorn

COPY app.py wsgi.py index.html /app/
COPY templates/ /app/templates/
COPY graphshield/ /app/graphshield/
COPY benchmarks/benchmark_results.json /app/benchmarks/benchmark_results.json

RUN mkdir -p /app/data && chown -R graphshield:graphshield /app

USER graphshield
EXPOSE 5000

HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
    CMD python -c "import urllib.request; r = urllib.request.urlopen('http://127.0.0.1:5000/readyz', timeout=3); assert r.status == 200"

CMD ["gunicorn", "--workers", "4", "--threads", "4", "--bind", "0.0.0.0:5000", "--timeout", "30", "--access-logfile", "-", "wsgi:app"]
