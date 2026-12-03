# Pruebas del sistema

## 1. RAG simple

- Mensaje: `¿Qué timeout recomienda requests?`
- Thread: `prueba-1`

```json
{
    "thread_id": "prueba-1",
    "answer": "`requests` no tiene un timeout por defecto y puede quedarse esperando indefinidamente, por lo que **se recomienda definir siempre un `timeout`** (idealmente usando una tupla como `(connect, read)`, por ejemplo `(3.05, 27)`, para controlar de forma independiente el tiempo de conexi\u00f3n y el de lectura).",
    "sources": [
        {
            "source": "reliability/timeouts_retries.md",
            "snippet": "# Timeouts y reintentos\n\n## Timeouts\nPor defecto requests no tiene timeout y puede quedarse esperando indefinidamente. Define siempre\n`timeout=`. Puede ser un n\u00famero o una tupla `(connect, read)`:\n\n``",
            "score": 0.01639344262295082
        },
        {
            "source": "basics/quickstart.md",
            "snippet": "# Quickstart de requests\n\nPara hacer una petici\u00f3n GET usa `requests.get(url)`. Devuelve un objeto `Response` con atributos como\n`status_code`, `headers`, `text` y el m\u00e9todo `json()` que decodifica el ",
            "score": 0.016001024065540194
        },
        {
            "source": "sessions/sessions.md",
            "snippet": "# Objetos Session\n\nUn objeto `requests.Session` persiste cookies entre peticiones y reutiliza la conexi\u00f3n TCP subyacente\nmediante connection pooling de urllib3, lo que mejora el rendimiento al llamar ",
            "score": 0.01575682382133995
        },
        {
            "source": "auth/authentication.md",
            "snippet": "# Autenticaci\u00f3n en requests\n\n## Basic Auth\nUsa `HTTPBasicAuth` o la tupla abreviada `auth=(\"usuario\", \"clave\")`:\n\n```python\nfrom requests.auth import HTTPBasicAuth\nrequests.get(url, auth=HTTPBasicAuth",
            "score": 0.01562881562881563
        },
        {
            "source": "advanced/streaming_uploads.md",
            "snippet": "# Streaming y subida de archivos\n\n## Descargas en streaming\nCon `stream=True` el cuerpo no se descarga hasta que lo consumes. Usa `iter_content(chunk_size)` para\nprocesar archivos grandes sin cargarlo",
            "score": 0.015625
        }
    ],
    "agents_used": [
        "researcher",
        "analyst"
    ]
}
```

## 2. Memoria entre turnos

- Mensaje: `Resumilo en una frase`
- Thread: `prueba-1`

```json
{
    "thread_id": "prueba-1",
    "answer": "Se recomienda definir siempre un `timeout` en las peticiones (usando un n\u00famero o una tupla `(connect, read)`) para evitar que `requests` se quede esperando indefinidamente, ya que no incluye un valor por defecto.",
    "sources": [
        {
            "source": "basics/quickstart.md",
            "snippet": "# Quickstart de requests\n\nPara hacer una petici\u00f3n GET usa `requests.get(url)`. Devuelve un objeto `Response` con atributos como\n`status_code`, `headers`, `text` y el m\u00e9todo `json()` que decodifica el ",
            "score": 0.016133229247983348
        },
        {
            "source": "sessions/sessions.md",
            "snippet": "# Objetos Session\n\nUn objeto `requests.Session` persiste cookies entre peticiones y reutiliza la conexi\u00f3n TCP subyacente\nmediante connection pooling de urllib3, lo que mejora el rendimiento al llamar ",
            "score": 0.016129032258064516
        },
        {
            "source": "auth/authentication.md",
            "snippet": "# Autenticaci\u00f3n en requests\n\n## Basic Auth\nUsa `HTTPBasicAuth` o la tupla abreviada `auth=(\"usuario\", \"clave\")`:\n\n```python\nfrom requests.auth import HTTPBasicAuth\nrequests.get(url, auth=HTTPBasicAuth",
            "score": 0.016009221311475412
        },
        {
            "source": "reliability/timeouts_retries.md",
            "snippet": "# Timeouts y reintentos\n\n## Timeouts\nPor defecto requests no tiene timeout y puede quedarse esperando indefinidamente. Define siempre\n`timeout=`. Puede ser un n\u00famero o una tupla `(connect, read)`:\n\n``",
            "score": 0.01562881562881563
        },
        {
            "source": "advanced/streaming_uploads.md",
            "snippet": "# Streaming y subida de archivos\n\n## Descargas en streaming\nCon `stream=True` el cuerpo no se descarga hasta que lo consumes. Usa `iter_content(chunk_size)` para\nprocesar archivos grandes sin cargarlo",
            "score": 0.015504807692307693
        }
    ],
    "agents_used": [
        "researcher",
        "analyst"
    ]
}
```

## 3. Cálculo con herramienta

- Mensaje: `Si hago 5 reintentos con backoff_factor 0.5, ¿cuánto espero en total?`
- Thread: `prueba-3`

```json
{
    "thread_id": "prueba-3",
    "answer": "Si realizas 5 reintentos con un `backoff_factor` de **0.5** utilizando `urllib3` (como en `requests`), el tiempo de espera se calcula de forma exponencial antes de cada intento seg\u00fan la f\u00f3rmula:\n\n$$\\text{sleep} = \\text{backoff\\_factor} \\times (2^{\\text{retry\\_number} - 1})$$\n\nEl desglose de la espera antes de cada uno de los 5 reintentos es el siguiente:\n\n* **Intento 1:** 0.5 segundos ($0.5 \\times 2^0$)\n* **Intento 2:** 1.0 segundo ($0.5 \\times 2^1$)\n* **Intento 3:** 2.0 segundos ($0.5 \\times 2^2$)\n* **Intento 4:** 4.0 segundos ($0.5 \\times 2^3$)\n* **Intento 5:** 8.0 segundos ($0.5 \\times 2^4$)\n\nSumando todos los tiempos de espera, el total que esperar\u00e1s si todos los intentos fallan es de **15.5 segundos**.",
    "sources": [
        {
            "source": "reliability/timeouts_retries.md",
            "snippet": "# Timeouts y reintentos\n\n## Timeouts\nPor defecto requests no tiene timeout y puede quedarse esperando indefinidamente. Define siempre\n`timeout=`. Puede ser un n\u00famero o una tupla `(connect, read)`:\n\n``",
            "score": 0.01639344262295082
        },
        {
            "source": "sessions/sessions.md",
            "snippet": "# Objetos Session\n\nUn objeto `requests.Session` persiste cookies entre peticiones y reutiliza la conexi\u00f3n TCP subyacente\nmediante connection pooling de urllib3, lo que mejora el rendimiento al llamar ",
            "score": 0.008064516129032258
        },
        {
            "source": "advanced/streaming_uploads.md",
            "snippet": "# Streaming y subida de archivos\n\n## Descargas en streaming\nCon `stream=True` el cuerpo no se descarga hasta que lo consumes. Usa `iter_content(chunk_size)` para\nprocesar archivos grandes sin cargarlo",
            "score": 0.007936507936507936
        },
        {
            "source": "auth/authentication.md",
            "snippet": "# Autenticaci\u00f3n en requests\n\n## Basic Auth\nUsa `HTTPBasicAuth` o la tupla abreviada `auth=(\"usuario\", \"clave\")`:\n\n```python\nfrom requests.auth import HTTPBasicAuth\nrequests.get(url, auth=HTTPBasicAuth",
            "score": 0.0078125
        },
        {
            "source": "basics/quickstart.md",
            "snippet": "# Quickstart de requests\n\nPara hacer una petici\u00f3n GET usa `requests.get(url)`. Devuelve un objeto `Response` con atributos como\n`status_code`, `headers`, `text` y el m\u00e9todo `json()` que decodifica el ",
            "score": 0.007692307692307693
        }
    ],
    "agents_used": [
        "researcher",
        "analyst"
    ]
}
```

## 4. Streaming SSE

```
data: {"type":"agent","data":"supervisor -> researcher","thread_id":"prueba-4"}
data: {"type":"agent","data":"researcher","thread_id":"prueba-4"}
data: {"type":"agent","data":"supervisor -> analyst","thread_id":"prueba-4"}
data: {"type":"agent","data":"analyst","thread_id":"prueba-4"}
data: {"type":"agent","data":"supervisor -> FINISH","thread_id":"prueba-4"}
data: {"type":"final","data":"Para configurar reintentos con backoff exponencial utilizando la librería `requests` y `urllib3`, puedes seguir los parámetros recomendados y utilizar el siguiente ejem
```

## 5. Fuera del corpus

- Mensaje: `¿Cuál es la capital de Francia?`
- Thread: `prueba-5`

```json
{
    "thread_id": "prueba-5",
    "answer": "No encontr\u00e9 informaci\u00f3n sobre esto en la documentaci\u00f3n disponible.",
    "sources": [],
    "agents_used": [
        "researcher"
    ]
}
```
