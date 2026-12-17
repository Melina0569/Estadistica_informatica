# Configuración

## Variables de entorno

`backend/config.py` usa `python-dotenv` para cargar `.env` y construye `postgresql+psycopg2://...`.

| Variable | Uso | Ejemplo no confidencial |
|---|---|---|
| `DB_HOST` | Host PostgreSQL | `localhost` |
| `DB_PORT` | Puerto PostgreSQL | `5432` |
| `DB_NAME` | Nombre de base de datos | `dataunmsm_dev` |
| `DB_USER` | Usuario de conexión | `dataunmsm_app` |
| `DB_PASSWORD` | Contraseña de conexión | `<definir-en-secreto>` |

El archivo existente contiene una contraseña real de desarrollo; no se reproduce aquí. Debe rotarse si fue compartida o publicada y el `.env` debe permanecer fuera del control de versiones.

## Configuración de frontend

`frontend/js/api.js` fija:

```js
const API_BASE_URL = ["localhost", "127.0.0.1", "::1"].includes(
  window.location.hostname
)
  ? "http://127.0.0.1:5000"
  : `${window.location.origin}/dataunmsm`;
```

La URL se selecciona según el host desde el que se abre el frontend. Las llamadas normalizan las rutas para que exista exactamente una barra entre la base y el endpoint. En producción, el proxy inverso debe publicar la API bajo `/dataunmsm` y quitar ese prefijo al reenviar las peticiones a Flask.

El backend limita CORS a `CORS_ALLOWED_ORIGINS`, una lista de orígenes separados por comas (esquema, host y puerto; sin rutas). Por defecto permite `https://ogpl.unmsm.edu.pe`, `http://127.0.0.1:5500` y `http://localhost:5500`. Si defines la variable en `.env`, incluye el origen exacto del servidor estático local; los cambios requieren reiniciar Flask. En producción, define solo el origen público porque las peticiones son same-origin y no requieren CORS.

No hay endpoints que requieran tokens. El frontend envía `Content-Type: application/json` en POST/PUT/PATCH JSON, multipart al subir archivos, y no envía `Authorization`.

## Publicación bajo `/dataunmsm`

El servidor HTTPS debe servir los estáticos del directorio `frontend` y reenviar las peticiones de API a Flask quitando el prefijo `/dataunmsm`. Ejemplo para Nginx (reemplaza la ruta del alias por la ubicación real del repositorio):

```nginx
location = /dataunmsm {
    return 301 /dataunmsm/frontend/index.html;
}

location = /dataunmsm/ {
    return 301 /dataunmsm/frontend/index.html;
}

location ^~ /dataunmsm/frontend/ {
    alias /srv/Estadistica_informatica/frontend/;
    index index.html;
}

location /dataunmsm/ {
    proxy_pass http://127.0.0.1:5000/;
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
    proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    proxy_set_header X-Forwarded-Proto $scheme;
}
```

Configura TLS/certificado en el virtual host HTTPS y redirige HTTP a HTTPS. Al ser same-origin, no se necesitan cabeceras CORS en Nginx; evita agregar `Access-Control-Allow-Origin: *` o duplicar las cabeceras de Flask-CORS. En desarrollo cross-origin, Flask-CORS responde al preflight `OPTIONS` para los métodos usados y `Content-Type`.

## Inicialización

`app.py` ejecuta `db.create_all()` y agrega, si no existen, columnas de correcciones, huella de archivo, contenido binario, `id_carga` y estado en tablas existentes. Es una operación de arranque, no una migración versionada.

## Pendientes de verificación

- Versión soportada de Python y PostgreSQL.
- Parámetros de pool, SSL y timeouts de PostgreSQL.
- Configurar `CORS_ALLOWED_ORIGINS` y el proxy inverso/servidor estático del entorno.
- Forma oficial de servir el frontend y URL por ambiente.
