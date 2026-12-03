#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

if [ ! -f .env ]; then
  echo "Falta .env. Ejecutá: cp .env.example .env y completá tus claves." >&2
  exit 1
fi

if [ ! -s data/chunks.jsonl ]; then
  echo "Falta data/chunks.jsonl. Con el venv activo, corré primero: python scripts/ingest.py" >&2
  exit 1
fi

docker compose up --build -d

echo
echo "API:     http://localhost:8000/docs"
echo "Phoenix: http://localhost:6006"
echo "Logs:    docker compose logs -f api"
echo "Detener: docker compose down"
