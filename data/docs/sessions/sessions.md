# Objetos Session

Un objeto `requests.Session` persiste cookies entre peticiones y reutiliza la conexión TCP subyacente
mediante connection pooling de urllib3, lo que mejora el rendimiento al llamar varias veces al mismo host.

```python
with requests.Session() as s:
    s.headers.update({"User-Agent": "mi-app/1.0"})
    s.get("https://httpbin.org/cookies/set/sessioncookie/123")
    r = s.get("https://httpbin.org/cookies")
```

Los valores definidos en la sesión (`s.headers`, `s.auth`, `s.params`, `s.proxies`) se fusionan con los
de cada petición individual. Usa la sesión como context manager para cerrar el pool automáticamente.
Las cookies se almacenan en `s.cookies`, una `RequestsCookieJar`.
