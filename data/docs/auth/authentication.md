# Autenticación en requests

## Basic Auth
Usa `HTTPBasicAuth` o la tupla abreviada `auth=("usuario", "clave")`:

```python
from requests.auth import HTTPBasicAuth
requests.get(url, auth=HTTPBasicAuth("user", "pass"))
```

## Tokens Bearer
No hay una clase incluida para Bearer; se envía el encabezado `Authorization` manualmente:

```python
requests.get(url, headers={"Authorization": "Bearer MI_TOKEN"})
```

## Autenticación personalizada
Puedes heredar de `requests.auth.AuthBase` e implementar `__call__(self, r)` para modificar la petición
(por ejemplo, firmar la URL). Para OAuth 1/2 se recomienda la librería complementaria `requests-oauthlib`.

## Digest Auth
`HTTPDigestAuth` implementa el esquema Digest definido en RFC 7616.
