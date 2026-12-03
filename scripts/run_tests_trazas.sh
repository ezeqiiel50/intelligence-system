#!/usr/bin/env bash
# Corre 5 consultas contra la API y guarda las respuestas en docs/pruebas.md
set -euo pipefail
cd "$(dirname "$0")/.."
API=${API:-http://localhost:8000}
PAUSA=${PAUSA:-60}
OUT=docs/pruebas.md
echo "# Pruebas del sistema" > "$OUT"

post() {  # $1 = título, $2 = mensaje, $3 = thread_id
  echo "Prueba: $1"
  {
    echo; echo "## $1"; echo
    echo "- Mensaje: \`$2\`"; echo "- Thread: \`$3\`"; echo
    echo '```json'
    curl -s -X POST "$API/chat" -H "Content-Type: application/json" \
      -d "{\"message\": \"$2\", \"thread_id\": \"$3\"}" | python3 -m json.tool
    echo '```'
  } >> "$OUT"
  sleep "$PAUSA"
}

post "1. RAG simple" "¿Qué timeout recomienda requests?" "prueba-1"
post "2. Memoria entre turnos" "Resumilo en una frase" "prueba-1"
post "3. Cálculo con herramienta" "Si hago 5 reintentos con backoff_factor 0.5, ¿cuánto espero en total?" "prueba-3"

echo "Prueba: 4. Streaming"
{
  echo; echo "## 4. Streaming SSE"; echo
  echo '```'
  curl -sN -X POST "$API/chat/stream" -H "Content-Type: application/json" \
    -d '{"message": "¿Cómo configuro reintentos con backoff?", "thread_id": "prueba-4"}' | grep -E '"type":"(agent|final)"' | cut -c1-200
  echo '```'
} >> "$OUT"
sleep "$PAUSA"

post "5. Fuera del corpus" "¿Cuál es la capital de Francia?" "prueba-5"
echo "Listo: $OUT"
