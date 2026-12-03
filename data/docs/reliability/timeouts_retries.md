# Timeouts y reintentos

## Timeouts
Por defecto requests no tiene timeout y puede quedarse esperando indefinidamente. Define siempre
`timeout=`. Puede ser un número o una tupla `(connect, read)`:

```python
requests.get(url, timeout=(3.05, 27))
```

Si se excede, se lanza `requests.exceptions.Timeout` (`ConnectTimeout` o `ReadTimeout`).

## Reintentos con backoff
requests no reintenta por sí solo. Monta un `HTTPAdapter` con la clase `Retry` de urllib3:

```python
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

retry = Retry(total=5, backoff_factor=0.5, status_forcelist=[429, 500, 502, 503, 504])
session = requests.Session()
session.mount("https://", HTTPAdapter(max_retries=retry))
```

El `backoff_factor` produce esperas exponenciales: 0.5s, 1s, 2s, 4s... entre intentos.
