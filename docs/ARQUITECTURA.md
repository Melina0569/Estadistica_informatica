# Arquitectura

## Visión general

```mermaid
flowchart LR
  U[Usuario / navegador] --> F[Frontend HTML CSS JavaScript]
  F -->|HTTP fetch| A[Flask API]
  A --> ORM[Flask-SQLAlchemy / SQLAlchemy]
  ORM --> DB[(PostgreSQL)]
  A --> XLSX[Excel mediante pandas/openpyxl]
```

El frontend consume las rutas `/api/...` desde el origen actual mediante `fetch`. Flask limita CORS a los orígenes de `CORS_ALLOWED_ORIGINS`; si frontend y API comparten origen, el navegador no requiere CORS. SQLAlchemy construye la URL PostgreSQL desde variables de entorno.

## Capas y flujo

1. `backend/app.py` crea la aplicación, carga `Config`, inicializa CORS y SQLAlchemy y registra los blueprints.
2. `backend/routes/` recibe peticiones, valida parámetros, consulta modelos y serializa respuestas JSON.
3. `backend/models/` declara tablas y relaciones ORM.
4. `backend/routes/estudiantes.py` procesa Excel con pandas y utiliza openpyxl para lectura/escritura auxiliar.
5. El navegador presenta `frontend/paginas/`, reutiliza `frontend/components/` y consume `frontend/js/api.js`.
6. El blueprint `backend/routes/analisis.py` calcula tablas estadísticas sobre estudiantes y su ingreso/matrícula más recientes; `backend/models/analisis.py` conserva reportes y resultados JSON en PostgreSQL.

## Estructura relevante

```text
backend/
  app.py                 Arranque Flask, registro de blueprints y creación/ajuste de tablas
  config.py              Carga de .env y URI SQLAlchemy
  extensions.py          Instancia compartida de SQLAlchemy
  utils.py               Utilidades del backend
  requirements.txt       Dependencias fijadas
  models/                Modelos ORM
  routes/                Endpoints
frontend/
  index.html              Panel inicial
  components/             header, sidebar y footer
  css/                    Estilos por módulo
  js/                     Consumo API y lógica de interfaz
  paginas/                Vistas de carga, consultas, indicadores y módulos
  assets/                 Iconos e imágenes
```

Los archivos de rutas `docentes.py`, `egresados.py`, `titulados.py` y `administrativos.py` están presentes, pero `app.py` no los importa ni registra. Por tanto, su disponibilidad no está verificada como parte de la aplicación ejecutable.

## Decisiones técnicas y consideraciones

- **Autenticación y autorización:** No se identificó una capa de autenticación o autorización en el código revisado. Se requiere verificar este aspecto antes del despliegue en producción.

- **CORS:** La aplicación permite solo los orígenes de `CORS_ALLOWED_ORIGINS`; para producción se configura `https://ogpl.unmsm.edu.pe`. La aplicación debe servirse detrás de HTTPS y un proxy que reenvíe `/api/` a Flask conservando el prefijo.

- **URL del backend:** Las rutas API se publican desde el origen del frontend, bajo `/api`; para desarrollo local, se puede usar `http://127.0.0.1:5000/api`.

- **Inicialización de la base de datos:** Durante el arranque se ejecutan operaciones de creación o modificación del esquema. Se recomienda evaluar el uso de migraciones controladas mediante Flask-Migrate/Alembic.

- **Registro de módulos:** La existencia de archivos de rutas no garantiza su disponibilidad. Los Blueprints deben estar registrados en `app.py` para que sus endpoints formen parte de la aplicación.
