FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    NUMEXPR_MAX_THREADS=8

WORKDIR /app

# Dependencias primero, para aprovechar la caché de capas
COPY pyproject.toml README.md ./
COPY src ./src
RUN pip install .

EXPOSE 8000
CMD ["sh", "-c", "uvicorn intelligence.api.main:app --host ${API_HOST:-0.0.0.0} --port ${API_PORT:-8000}"]
