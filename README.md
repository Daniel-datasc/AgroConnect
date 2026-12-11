# AgroConnect API

API REST para gestionar agricultores, cultivos, inventarios y reportes de sostenibilidad.
Proyecto de la asignatura Back End (IP Chile). Construida con Django 5.2, Django REST Framework y PostgreSQL.

**Documentación interactiva (Swagger):** `/api/docs/` · **Estado:** `/api/salud/`

> Si la API está desplegada en un plan gratuito, la primera visita después de un rato sin uso puede tardar cerca de un minuto en responder (el servicio y la base de datos se "despiertan"). Las siguientes son rápidas.

## Arquitectura

| Capa | Archivo | Responsabilidad |
|------|---------|-----------------|
| Modelos | `core/models.py` | Entidades, relaciones y restricciones |
| Serializadores | `core/serializers.py` | Validación y transformación de datos |
| Servicios | `core/services.py` | Reglas de negocio (stock, alta de agricultores) |
| Selectores | `core/selectors.py` | Consultas del ORM (`filter`, `annotate`, `aggregate`) y alcance por rol |
| Permisos | `core/permissions.py`, `core/roles.py` | Administrador y agricultor |
| Vistas | `core/views.py` | ViewSets delgados que delegan en servicios y selectores |

## Endpoints

| Ruta | Descripción |
|------|-------------|
| `POST /api/auth/token/` | Obtiene el par de tokens JWT (`username` = correo) |
| `POST /api/auth/token/refresh/` | Renueva el token de acceso |
| `/api/agricultores/` | CRUD de agricultores (crear y eliminar: solo administrador) |
| `/api/cultivos/` | CRUD de cultivos; filtros `?agricultor=` y `?tipo=` |
| `/api/inventario/` | Registro de insumos; `GET/POST /api/inventario/{id}/movimientos/` valida el stock |
| `/api/reportes/` | Creación y listado de reportes; filtros por cultivo y fechas |
| `GET /api/reportes/resumen/` | Resumen con `filter()`, `annotate()` y `aggregate()`; admite `?desde=&hasta=` |

Todas las rutas (salvo login, documentación y estado) exigen `Authorization: Bearer <token>`.

## Roles

- **Administrador** (`is_staff`): acceso total a todas las entidades.
- **Agricultor**: solo ve y gestiona sus propios cultivos, inventario y reportes. Un recurso ajeno responde 404.

## Seguridad aplicada

- JWT (`djangorestframework-simplejwt`), tokens de acceso de 30 minutos, límite de intentos de login.
- `SECURE_SSL_REDIRECT`, cookies `Secure`, HSTS, `CsrfViewMiddleware`, cabeceras `nosniff` y `X-Frame-Options`.
- CORS restrictivo por lista blanca (`CORS_ALLOWED_ORIGINS`).
- Acceso a datos exclusivamente con el ORM (sin SQL crudo); respuestas solo JSON.
- Secretos únicamente por variables de entorno; sin contraseñas en el código.
- Análisis: `pip-audit` (dependencias), `bandit` (código), Sentry (errores) y logging de eventos de seguridad.

## Ejecución local

    python -m venv .venv && source .venv/bin/activate
    pip install -r requirements-dev.txt
    cp .env.example .env        # completa SECRET_KEY y DATABASE_URL
    export $(grep -v '^#' .env | xargs)
    python manage.py migrate
    DEMO_PASSWORD='una-clave-larga-123' python manage.py seed_demo   # datos de ejemplo
    python manage.py runserver

Con `DEBUG=true` no se fuerza HTTPS. Para PostgreSQL local o en Neon basta con definir `DATABASE_URL`.

Usuarios de demostración (clave = valor de `DEMO_PASSWORD`): `admin@example.com`, `maria.soto@example.com`, `pedro.rojas@example.com`.

## Pruebas y análisis

    python -m pytest -v
    bandit -c pyproject.toml -r .
    pip-audit -r requirements.txt
    python manage.py check --deploy

Para dejar evidencia de la base de datos (tablas, restricciones, poblamiento), ejecuta `DATABASE_URL='...' ./scripts/evidencia_bd.sh` (requiere el cliente `psql`).

El front end está en `frontend/` (ver su README).

Los resultados guardados están en `docs/evidencias/`. Las migraciones se explican en `docs/MIGRACIONES.md` y el modelo entidad-relación en `docs/modelo-entidad-relacion.png`.

## Despliegue (Render + Neon)

1. **Neon:** crear un proyecto y copiar la cadena de conexión PostgreSQL.
2. **Render:** *New → Web Service* desde el repositorio de GitHub. Runtime Python, plan gratuito.
   - Build command: `./build.sh`
   - Start command: `gunicorn config.wsgi:application`
   - Health check path: `/api/salud/`
3. Variables de entorno en Render: `PYTHON_VERSION=3.12.8`, `DEBUG=false`, `SECRET_KEY` (valor largo y aleatorio), `DATABASE_URL` (la de Neon), `CORS_ALLOWED_ORIGINS` (URL del front end), `DEMO_PASSWORD` (para cargar los usuarios de demostración) y, opcionalmente, `SENTRY_DSN`.
4. Render inyecta `RENDER_EXTERNAL_HOSTNAME`, que se agrega solo a `ALLOWED_HOSTS`.

El archivo `render.yaml` describe el mismo servicio por si se prefiere usar un Blueprint.
