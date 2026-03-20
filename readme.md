# Plans & Billing API

> **API REST para gestión de planes, features y facturación de aplicaciones SaaS. Permite a organizaciones suscribirse a planes con features configurables, con seguimiento de uso, órdenes y transacciones.**

## Características

| Categoría | Funcionalidad |
|---|---|
| **Dominio** | Planes, features, organizaciones, suscripciones, órdenes y transacciones |
| **Arquitectura** | Patrón MVC (Routes → Controllers → Models), API versionada por sub-apps |
| **Respuestas** | Envelope estándar (`ApiResponse[T]`) con helpers `success()`, `paginated()`, `empty()` |
| **Middlewares** | Context, Logger (configurable), CORS, Rate Limiting, Request Size |
| **Base de Datos** | MySQL con SQLAlchemy (SQL directo + pool de conexiones) |
| **Migraciones** | Alembic configurado con migración inicial de 14 tablas |
| **Errores** | Handlers globales para `AppHttpException`, `RequestValidationError`, `RateLimitExceeded` |
| **Paginación** | `PaginationDep` inyectable con `Depends()`, respuesta estandarizada |
| **Logging** | Logger centralizado con trazabilidad por Request ID |
| **Configuración** | Variables de entorno centralizadas en `environments.py` |

---

## Inicio Rápido

### 1. Clonar y preparar

```bash
git clone <repositorio>
cd plans-billing-fastapi
```

### 2. Instalar uv (gestor de paquetes)

```bash
# Linux / macOS
curl -LsSf https://astral.sh/uv/install.sh | sh

# Windows (PowerShell)
powershell -c "irm https://astral.sh/uv/install.ps1 | iex"
```

### 3. Instalar dependencias

```bash
uv sync
```

### 4. Configurar entorno

```bash
cp .env.example .env
```

Editar `.env` con tus valores (ver [Variables de Entorno](#variables-de-entorno)).

### 5. Inicializar base de datos

```bash
# Crear las tablas via Alembic
uv run alembic upgrade head

# Alternativa: ejecutar el DDL directamente
mysql -u <user> -p <database> < database/tables.sql
```

### 6. Ejecutar

```bash
uv run uvicorn main:app --reload
```

### 7. Verificar

| URL | Descripción |
|---|---|
| `http://localhost:8000/health` | Health check |
| `http://localhost:8000/api/v1/docs` | Swagger UI |
| `http://localhost:8000/api/v1/redoc` | ReDoc |
| `http://localhost:8000/api/v1/plans/` | Planes disponibles (público) |

---

## Variables de Entorno

```env
# ======= Application =======
APP_ENV=development          # development | production
APP_NAME="Plans & Billing API"
SECRET_KEY=tu_clave_secreta  # python -c "import secrets; print(secrets.token_hex(32))"

# ======= Logger =======
LOGGER_LEVEL=INFO
LOGGER_MIDDLEWARE_ENABLED=True
LOGGER_MIDDLEWARE_SHOW_HEADERS=False
LOGGER_MIDDLEWARE_SHOW_QUERY_PARAMS=True
LOGGER_MIDDLEWARE_SHOW_BODY=True
LOGGER_MIDDLEWARE_SHOW_PATH_PARAMS=True
LOGGER_EXCEPTIONS_ENABLED=False

# ======= Docs =======
DOCS_ENABLED=True            # False = desactiva /docs, /redoc y /openapi.json

# ======= Rate Limiting =======
RATE_LIMIT_DEFAULT=100/minute

# ======= Pagination =======
PAGINATION_MAX_SIZE=50

# ======= Request Size =======
REQUEST_MAX_SIZE_MB=10

# ======= CORS =======
CORS_ORIGINS=*

# ======= Database =======
DB_HOST=localhost
DB_USER=username
DB_PASS=password
DB_NAME=plans_billing
DB_PORT=3306
```

---

## Estructura del Proyecto

```
plans-billing-fastapi/
├── app/
│   ├── core/
│   │   ├── context.py          # ContextVars de request (Request ID, IP, método, etc.)
│   │   ├── database.py         # Clase Database (SQL directo, pool de conexiones)
│   │   ├── environments.py     # Todas las variables de entorno centralizadas
│   │   ├── limiter.py          # Singleton de slowapi Limiter (rate limiting)
│   │   ├── logger.py           # get_logger() centralizado
│   │   └── versioned_app.py    # Factory create_versioned_app() para sub-apps versionadas
│   ├── controllers/
│   │   ├── user_controller.py          # CRUD de usuarios
│   │   ├── organization_controller.py  # CRUD de organizaciones y miembros
│   │   ├── plan_controller.py          # CRUD de planes + asignación de features
│   │   ├── feature_controller.py       # CRUD del catálogo de features
│   │   ├── subscription_controller.py  # Suscribir, cancelar, upgrade/downgrade
│   │   └── order_controller.py         # Consulta de órdenes y transacciones
│   ├── exceptions/
│   │   ├── AppHttpException.py         # Excepción HTTP personalizada con tracking
│   │   ├── HandlerExceptions.py        # Handlers globales
│   │   └── __init__.py
│   ├── middleware/
│   │   ├── ContextMiddleware.py        # Genera Request ID, establece ContextVars
│   │   ├── LoggerMiddleware.py         # Logging de requests/responses
│   │   └── RequestSizeMiddleware.py    # Valida tamaño máximo de body
│   ├── models/
│   │   ├── base.py                     # DeclarativeBase, TimestampMixin (SQLAlchemy 2.0)
│   │   ├── user.py                     # Modelo ORM User (para Alembic autogenerate)
│   │   ├── user_model.py               # SQL directo — usuarios
│   │   ├── organization_model.py       # SQL directo — organizaciones y miembros
│   │   ├── plan_model.py               # SQL directo — planes y plan_features
│   │   ├── feature_model.py            # SQL directo — catálogo de features
│   │   ├── subscription_model.py       # SQL directo — suscripciones y usage_records
│   │   ├── order_model.py              # SQL directo — órdenes
│   │   ├── transaction_model.py        # SQL directo — transacciones
│   │   └── __init__.py                 # Exporta modelos ORM para Alembic
│   ├── routes/
│   │   ├── health.py                   # GET /health
│   │   └── v1/
│   │       ├── routes.py               # Agregador de todos los routers v1
│   │       ├── test.py                 # Endpoints de ejemplo
│   │       ├── users.py                # /users
│   │       ├── organizations.py        # /organizations + /members
│   │       ├── plans.py                # GET /plans (público) + /admin/plans
│   │       ├── features.py             # /admin/features
│   │       ├── subscriptions.py        # /organizations/{org_id}/subscription*
│   │       └── orders.py               # /organizations/{org_id}/orders + /admin/orders
│   ├── schemas/
│   │   ├── user.py                     # UserCreate, UserUpdate, UserOut
│   │   ├── organization.py             # OrganizationCreate/Update/Out, OrgMember*
│   │   ├── plan.py                     # PlanCreate/Update/Out, PlanFeature*, PlanWithFeaturesOut
│   │   ├── feature.py                  # FeatureCreate, FeatureUpdate, FeatureOut
│   │   ├── subscription.py             # SubscriptionCreate/Out, UsageOut
│   │   ├── order.py                    # OrderOut, OrderWithTransactionOut, TransactionOut
│   │   └── __init__.py
│   └── utils/
│       ├── dict_utils.py               # _sanitize_dict() (uso interno)
│       ├── file_upload.py              # save_upload() / save_uploads()
│       ├── pagination.py               # PaginationParams, PaginationDep
│       └── response.py                 # ApiResponse[T], success(), paginated(), empty()
├── alembic/
│   ├── versions/
│   │   └── 0001_initial_schema.py      # Migración inicial — 14 tablas
│   └── env.py                          # Configuración Alembic + filtro include_object
├── database/
│   └── tables.sql                      # DDL completo de referencia
├── docs/                               # Documentación de componentes de infraestructura
├── main.py                             # Punto de entrada
├── pyproject.toml
└── .env.example
```

---

## Endpoints de la API

### Públicos (para el frontend)

```
GET  /api/v1/plans/          → Lista planes activos con features anidadas
GET  /api/v1/plans/{slug}    → Detalle de un plan con sus features
```

### Usuarios

```
GET    /api/v1/users/              → Lista paginada de usuarios
GET    /api/v1/users/{id}          → Detalle de usuario
POST   /api/v1/users/              → Crear usuario
PUT    /api/v1/users/{id}          → Actualizar usuario
DELETE /api/v1/users/{id}          → Eliminar usuario
```

### Organizaciones

```
GET    /api/v1/organizations/                              → Lista paginada
GET    /api/v1/organizations/{org_id}                      → Detalle
POST   /api/v1/organizations/                              → Crear organización
PUT    /api/v1/organizations/{org_id}                      → Actualizar
DELETE /api/v1/organizations/{org_id}                      → Soft delete

GET    /api/v1/organizations/{org_id}/members              → Lista miembros
POST   /api/v1/organizations/{org_id}/members              → Agregar miembro
PUT    /api/v1/organizations/{org_id}/members/{user_id}    → Cambiar rol
DELETE /api/v1/organizations/{org_id}/members/{user_id}    → Remover miembro
```

### Suscripciones

```
GET    /api/v1/organizations/{org_id}/subscription         → Suscripción activa (con plan)
GET    /api/v1/organizations/{org_id}/subscriptions        → Historial
POST   /api/v1/organizations/{org_id}/subscription         → Suscribirse a un plan
DELETE /api/v1/organizations/{org_id}/subscription         → Cancelar suscripción activa
GET    /api/v1/organizations/{org_id}/subscription/usage   → Uso de features en ciclo activo
```

### Órdenes (por organización)

```
GET /api/v1/organizations/{org_id}/orders              → Órdenes de la organización
GET /api/v1/organizations/{org_id}/orders/{order_id}   → Orden + transacción
```

### Admin — Planes

```
GET    /api/v1/admin/plans/                                    → Lista todos los planes
GET    /api/v1/admin/plans/{plan_id}                           → Detalle de plan
POST   /api/v1/admin/plans/                                    → Crear plan
PUT    /api/v1/admin/plans/{plan_id}                           → Actualizar plan
DELETE /api/v1/admin/plans/{plan_id}                           → Eliminar plan

GET    /api/v1/admin/plans/{plan_id}/features                  → Features del plan
POST   /api/v1/admin/plans/{plan_id}/features                  → Asignar feature
PUT    /api/v1/admin/plans/{plan_id}/features/{feature_id}     → Actualizar límite
DELETE /api/v1/admin/plans/{plan_id}/features/{feature_id}     → Remover feature
```

### Admin — Features

```
GET    /api/v1/admin/features/              → Catálogo de features (con filtros)
GET    /api/v1/admin/features/{feature_id}  → Detalle de feature
POST   /api/v1/admin/features/              → Crear feature
PUT    /api/v1/admin/features/{feature_id}  → Actualizar feature
DELETE /api/v1/admin/features/{feature_id}  → Eliminar feature
```

### Admin — Órdenes

```
GET /api/v1/admin/orders/              → Todas las órdenes (paginada)
GET /api/v1/admin/orders/{order_id}    → Orden + transacción
```

---

## Flujo de Suscripción

Al suscribir una organización a un plan, el sistema ejecuta un flujo atómico de 4 pasos:

```
1. Crear orden (status: pending)
      ↓
2. Registrar transacción exitosa (gateway: internal)
      ↓
3. Marcar orden como pagada (status: paid)
      ↓
4. Crear suscripción vinculada a la orden y transacción
```

**Comportamiento:**
- Si la organización ya tiene una suscripción activa → se cancela antes de crear la nueva.
- Si intenta suscribirse al mismo plan activo → error 409.
- Si el plan tiene `trial_days > 0` → suscripción en estado `trialing`, monto = $0.
- El tipo de orden se determina automáticamente: `new` | `upgrade` | `downgrade`.

---

## Formato de Respuestas

**Respuesta exitosa:**
```json
{ "data": { "id": 1, "name": "Pro Plan" } }
```

**Lista paginada:**
```json
{
  "data": [...],
  "pagination": {
    "page": 1, "size": 20, "total": 150,
    "pages": 8, "has_next": true, "has_prev": false
  }
}
```

**Sin contenido (DELETE):**
```json
{ "message": "Eliminado exitosamente" }
```

**Error:**
```json
{ "detail": { "msg": "Plan no encontrado", "type": "AppHttpException" } }
```

---

## Base de Datos

14 tablas en orden de dependencias FK:

| # | Tabla | Descripción |
|---|-------|-------------|
| 1 | `users` | Administradores del sistema y miembros de organizaciones |
| 2 | `organizations` | Tenants/clientes que se suscriben a planes |
| 3 | `organization_users` | Relación org ↔ user con roles (owner/admin/member/viewer) |
| 4 | `plans` | Catálogo de planes (monthly/yearly/one_time) |
| 5 | `features` | Catálogo de features con tipo, unidad y categoría |
| 6 | `plan_features` | Features asignadas a cada plan con límites |
| 7 | `feature_overage_config` | Configuración de cobro por exceso de uso |
| 8 | `feature_tier_pricing` | Precios escalonados por volumen |
| 9 | `orders` | Órdenes comerciales (new/upgrade/downgrade) |
| 10 | `transactions` | Pagos asociados a órdenes |
| 11 | `subscriptions` | Suscripción activa de una org con FK a orden y transacción |
| 12 | `subscription_topups` | Recargas puntuales sobre suscripciones |
| 13 | `overage_records` | Cobros por uso excedido |
| 14 | `usage_records` | Consumo acumulado de features por ciclo de facturación |

---

## Comandos de Referencia

```bash
# Desarrollo
uv run uvicorn main:app --reload
uv run uvicorn main:app --reload --host 0.0.0.0 --port 8080

# Dependencias
uv add <paquete>
uv add --group dev <paquete>
uv remove <paquete>
uv sync

# Migraciones
uv run alembic upgrade head
uv run alembic downgrade -1
uv run alembic current
uv run alembic history
uv run alembic revision --autogenerate -m "descripción"
```

---

## Tecnologías

- **[FastAPI](https://fastapi.tiangolo.com/)** — Framework web moderno y rápido
- **[SQLAlchemy 2.0](https://docs.sqlalchemy.org/)** — ORM y SQL toolkit con pool de conexiones
- **[Alembic](https://alembic.sqlalchemy.org/)** — Migraciones de base de datos
- **[MySQL](https://www.mysql.com/)** — Base de datos relacional con charset utf8mb4
- **[Pydantic v2](https://docs.pydantic.dev/)** — Validación de datos y schemas
- **[slowapi](https://github.com/laurentS/slowapi)** — Rate limiting para Starlette/FastAPI
- **[uv](https://github.com/astral-sh/uv)** — Gestor de paquetes ultrarrápido
- **[Ruff](https://docs.astral.sh/ruff/)** — Linter y formateador extremadamente rápido
- **Python 3.13+**
