# Quickstart de requests

Para hacer una petición GET usa `requests.get(url)`. Devuelve un objeto `Response` con atributos como
`status_code`, `headers`, `text` y el método `json()` que decodifica el cuerpo como JSON.

## Parámetros de query string
Pasa un diccionario al argumento `params` y requests lo codifica en la URL:

```python
r = requests.get("https://httpbin.org/get", params={"q": "python", "page": 2})
print(r.url)  # https://httpbin.org/get?q=python&page=2
```

## Enviar datos
Con `requests.post(url, data={...})` se envía un formulario codificado. Con `json={...}` se serializa el
diccionario a JSON y se añade el encabezado `Content-Type: application/json` automáticamente.

## Manejo de errores
Llama a `response.raise_for_status()` para lanzar `requests.HTTPError` ante códigos 4xx o 5xx.
