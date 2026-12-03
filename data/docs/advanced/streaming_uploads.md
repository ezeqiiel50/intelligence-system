# Streaming y subida de archivos

## Descargas en streaming
Con `stream=True` el cuerpo no se descarga hasta que lo consumes. Usa `iter_content(chunk_size)` para
procesar archivos grandes sin cargarlos completos en memoria:

```python
with requests.get(url, stream=True) as r:
    r.raise_for_status()
    with open("archivo.bin", "wb") as f:
        for chunk in r.iter_content(chunk_size=8192):
            f.write(chunk)
```

`iter_lines()` es útil para respuestas línea a línea, como Server-Sent Events.

## Subida multipart
Pasa un diccionario al argumento `files` para enviar `multipart/form-data`:

```python
with open("reporte.pdf", "rb") as f:
    requests.post(url, files={"file": ("reporte.pdf", f, "application/pdf")})
```

Para cuerpos muy grandes, pasa un generador o un objeto archivo en `data=` y requests usará
`Transfer-Encoding: chunked`.
