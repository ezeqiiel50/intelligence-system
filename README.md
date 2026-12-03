# Intelligence System

Sistema de IA con **RAG híbrido + agentes con Supervisor (LangGraph) + API FastAPI + trazabilidad (Arize Phoenix)**. Todo el I/O es async, las entradas y salidas están validadas con Pydantic y las conversaciones persisten en un checkpointer SQLite.

## Arquitectura

```mermaid
flowchart TD
    U([Usuario / API]) --> A[FastAPI<br/>/chat · /chat/stream · /health]
    A --> S{Supervisor}
    S -->|researcher| R[Researcher<br/>buscar_conocimiento]
    S -->|analyst| N[Analyst<br/>calculadora · sentimiento]
    S -->|FINISH| Y[Synthesizer]
    R --> S
    N --> S
    Y --> A
    R -.-> P[(Pinecone<br/>denso)]
    R -.-> B[(BM25<br/>léxico)]
    R -.->|similitud < umbral| X[SIN INFORMACIÓN]
    X -.-> S
    A -.-> C[(SQLite<br/>Checkpointer)]
    A -.-> O[Arize Phoenix<br/>trazas]
```

El Supervisor valida con una rúbrica los resultados de cada worker y decide el siguiente paso o termina (`FINISH`). Tiene un tope de pasos configurable (`MAX_STEPS`) para evitar bucles. Si la base de conocimiento no tiene nada relevante para la consulta, el Supervisor termina directo y el Synthesizer responde sin llamar al LLM.

## Componentes

| Capa | Detalle |
|---|---|
| RAG | Búsqueda híbrida: Pinecone (denso, coseno) + BM25 en memoria, fusionados con RRF ponderada. Chunks de 600 tokens con overlap de 80 |
| Filtro de relevancia | Si la mejor similitud coseno es menor que `RAG_MIN_DENSE_SCORE`, la búsqueda devuelve "SIN INFORMACIÓN EN LA BASE" |
| Agentes | Supervisor + `researcher` + `analyst` + `synthesizer`, con salida estructurada del Supervisor (`SupervisorDecision`) |
| Persistencia | `AsyncSqliteSaver` de LangGraph; cada conversación se identifica con `thread_id` |
| API | FastAPI async, documentación Swagger en `/docs` |
| Observabilidad | OpenTelemetry/OpenInference hacia Arize Phoenix |
| LLM | Gemini por defecto; OpenAI opcional con `LLM_PROVIDER=openai` |

## Requisitos

- Docker y Docker Compose
- Claves de Google AI Studio (Gemini) y de Pinecone
- Para la ingesta y los tests: Python 3.12+

## Puesta en marcha

```bash
cp .env.example .env          # completá GOOGLE_API_KEY, PINECONE_API_KEY, PINECONE_INDEX_NAME

python3 -m venv .venv && source .venv/bin/activate
pip install -e .
python scripts/ingest.py      # indexa data/docs en Pinecone y genera data/chunks.jsonl
python scripts/calibrar_umbral.py   # opcional: ayuda a fijar RAG_MIN_DENSE_SCORE

./run.sh                      # levanta API y Phoenix con Docker Compose
```

- API y Swagger: http://localhost:8000/docs
- Phoenix: http://localhost:6006

Para detener: `docker compose down`.

## Uso

```bash
curl -X POST localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "¿Qué timeout recomienda requests?", "thread_id": "demo-1"}'
```

Usá el mismo `thread_id` para continuar una conversación; sobrevive a reinicios del servidor.

| Endpoint | Descripción |
|---|---|
| `POST /chat` | Ejecuta el grafo y devuelve respuesta, fuentes y agentes usados |
| `POST /chat/stream` | Igual, por SSE: eventos `agent`, `token` y `final` |
| `GET /health` | Estado del checkpointer y de Pinecone |

## Variables de entorno

Ver `.env.example`. Las principales:

| Variable | Descripción |
|---|---|
| `LLM_PROVIDER` | `gemini` (por defecto) u `openai` |
| `GOOGLE_API_KEY`, `PINECONE_API_KEY` | Credenciales |
| `PINECONE_INDEX_NAME`, `PINECONE_NAMESPACE` | Índice y namespace |
| `RAG_MIN_DENSE_SCORE` | Similitud mínima para considerar un documento relevante |
| `MAX_STEPS` | Tope de pasos del Supervisor |
| `TAVILY_API_KEY` | Opcional; habilita búsqueda web (desactivada por defecto) |

## Pruebas

```bash
pytest -v                          # 19 tests unitarios, sin red
./scripts/run_tests_trazas.sh      # 5 consultas reales; resultados en docs/pruebas.md
```

Las cinco consultas cubren caminos distintos del sistema:

| # | Consulta | Qué demuestra |
|---|---|---|
| 1 | `¿Qué timeout recomienda requests?` | RAG con fuentes |
| 2 | `Resumilo en una frase` (mismo thread) | Memoria vía checkpointer |
| 3 | `Si hago 5 reintentos con backoff_factor 0.5, ¿cuánto espero en total?` | Analyst con la tool `calculadora` |
| 4 | `¿Cómo configuro reintentos con backoff?` por `/chat/stream` | Streaming SSE |
| 5 | `¿Cuál es la capital de Francia?` | Pregunta fuera del corpus |

Los resultados completos están en [`docs/pruebas.md`](docs/pruebas.md). Trazas en Phoenix (proyecto `intelligence-system`):

## Estructura

```
src/intelligence/
  config.py  schemas.py  llm.py  observability.py
  rag/       embeddings.py  retriever.py
  agents/    state.py  tools.py  workers.py  supervisor.py  graph.py  runtime.py
  api/       main.py
scripts/     ingest.py  evaluate.py  calibrar_umbral.py  check_persistence.py  run_tests_trazas.sh
tests/
docs/        pruebas.md  img/
data/        docs/ (corpus)  golden_set.json
```

## Limitaciones conocidas

- **Umbral de relevancia calibrado a mano.** `RAG_MIN_DENSE_SCORE=0.60` se eligió con `scripts/calibrar_umbral.py` sobre un corpus chico (5 chunks). Con otro corpus o modelo de embeddings hay que recalibrarlo.
- **Alucinaciones parciales.** El sistema se ciñe a la documentación y responde "No encontré información" cuando nada es relevante, pero el modelo puede completar datos que el documento no trae (por ejemplo, la fórmula de backoff de la prueba 3). Reduce las alucinaciones, no las elimina.
- **Seguimientos cerca del umbral.** Las consultas sobre la conversación ("Resumilo en una frase") puntúan ~0.62, apenas por encima del umbral.
- **`score` de las fuentes.** Son valores de fusión RRF (~0.01–0.02), no similitudes coseno.
- **Streaming.** El evento `final` trae la respuesta completa; un cliente que concatene los `token` puede ver el último fragmento repetido. Conviene reemplazar el texto por `final` al terminar.
- **Cuota de Gemini.** En el free tier (15 requests por minuto) conviene espaciar las consultas; cada turno hace entre 8 y 10 llamadas al LLM.
- **Búsqueda web desactivada** por defecto (`TAVILY_API_KEY` vacío), para que las respuestas salgan solo de la base de conocimiento.
