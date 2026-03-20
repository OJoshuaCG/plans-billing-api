# Plans & Billing API - Guía para Agentes de IA

Este documento proporciona contexto y guías para agentes de IA que trabajen en este proyecto.

## Descripción del Proyecto

**Plans & Billing API** — sistema de gestión de planes, features y facturación para aplicaciones SaaS. Permite a organizaciones suscribirse a planes con features configurables, con seguimiento de uso, órdenes y transacciones.

Fue desarrollado sobre una plantilla profesional de FastAPI. Mantiene toda la infraestructura del template original (middlewares, versionado de API, rate limiting, logging, etc.) y agrega la lógica de dominio de planes y billing.

### Dominio de Negocio

- **Planes** (`plans`): Productos con precio, ciclo de facturación (monthly/yearly/one_time) y período de prueba opcional.
- **Features** (`features`): Capacidades o límites del sistema (ej. `api_calls`, `storage_gb`). Cada feature tiene una clave única, tipo de dato y unidad.
- **Plan Features** (`plan_features`): Asignación de features a planes con límites configurados por plan.
- **Organizaciones** (`organizations`): Tenants del sistema. Cada organización se suscribe a un plan.
- **Suscripciones** (`subscriptions`): Relación activa entre organización y plan. Una org puede tener solo una suscripción activa. Incluye soporte para trials, upgrades y downgrades.
- **Órdenes** (`orders`): Registro de cada transacción comercial (new/upgrade/downgrade). Estado: pending → paid.
- **Transacciones** (`transactions`): Pago efectivo asociado a una orden. Status: success/failed/pending.
- **Uso** (`usage_records`): Consumo acumulado de features por suscripción en el ciclo activo.
- **Usuarios** (`users`): Administradores del sistema (`is_superuser=1`) o miembros de organizaciones (vía `organization_users`).

### Arquitectura: Pseudo-MVC (Sin Vista)

**Routes → Controllers → Models → Database**

- **Routes** (`app/routes/`): Definen endpoints, validan entrada con Pydantic schemas
- **Controllers** (`app/controllers/`): Lógica de negocio y orquestación
- **Models** (`app/models/`): Interacción con base de datos (SQL directo o ORM)

### Arquitectura de API Versioning

Cada versión de API es una **sub-app FastAPI independiente** montada en el app principal:

```
main.py (FastAPI principal)
  ├── GET /health          ← en el app principal, sin middlewares de versión
  ├── /api/v1 → v1_app    ← sub-app con su propio stack de middlewares
  └── /api/v2 → v2_app    ← sub-app independiente (a futuro)
```

`create_versioned_app()` en `app/core/versioned_app.py` crea sub-apps con todo configurado: middlewares, handlers de excepciones, rate limiting, CORS, documentación.

## Estructura de Carpetas

```
plans-billing-fastapi/
├── app/
│   ├── core/
│   │   ├── environments.py     # Todas las variables de entorno
│   │   ├── logger.py           # Sistema de logging centralizado
│   │   ├── context.py          # ContextVars de request (Request ID, IP, etc.)
│   │   ├── database.py         # Gestión de conexiones (pool SQLAlchemy)
│   │   ├── limiter.py          # Singleton Limiter de SlowAPI
│   │   └── versioned_app.py    # Factory create_versioned_app()
│   ├── controllers/
│   │   ├── user_controller.py          # CRUD usuarios
│   │   ├── organization_controller.py  # CRUD orgs + miembros
│   │   ├── plan_controller.py          # CRUD planes + asignación de features
│   │   ├── feature_controller.py       # CRUD features (catálogo)
│   │   ├── subscription_controller.py  # Suscribir, cancelar, upgrade/downgrade
│   │   └── order_controller.py         # Consulta de órdenes y transacciones
│   ├── exceptions/
│   │   ├── AppHttpException.py # Excepción personalizada con tracking
│   │   ├── HandlerExceptions.py# Handlers globales de excepciones
│   │   └── __init__.py
│   ├── middleware/
│   │   ├── ContextMiddleware.py    # Request ID + ContextVars
│   │   ├── LoggerMiddleware.py     # Logging de requests/responses
│   │   └── RequestSizeMiddleware.py# Límite de tamaño de request
│   ├── models/
│   │   ├── base.py                 # DeclarativeBase + TimestampMixin SQLAlchemy 2.0
│   │   ├── user.py                 # Modelo ORM User (para Alembic)
│   │   ├── user_model.py           # SQL directo — usuarios
│   │   ├── organization_model.py   # SQL directo — organizaciones y miembros
│   │   ├── plan_model.py           # SQL directo — planes y plan_features
│   │   ├── feature_model.py        # SQL directo — features (catálogo)
│   │   ├── subscription_model.py   # SQL directo — suscripciones y usage
│   │   ├── order_model.py          # SQL directo — órdenes
│   │   ├── transaction_model.py    # SQL directo — transacciones
│   │   └── __init__.py             # CRÍTICO: todos los modelos ORM deben importarse aquí
│   ├── routes/
│   │   ├── health.py               # GET /health (en app principal)
│   │   └── v1/
│   │       ├── routes.py           # Agregador principal de routers v1
│   │       ├── test.py             # Endpoints de ejemplo/testing
│   │       ├── users.py            # CRUD /users
│   │       ├── organizations.py    # CRUD /organizations + /members
│   │       ├── plans.py            # GET /plans (público) + admin /admin/plans
│   │       ├── features.py         # Admin /admin/features
│   │       ├── subscriptions.py    # /organizations/{org_id}/subscription*
│   │       └── orders.py           # /organizations/{org_id}/orders + /admin/orders
│   ├── schemas/
│   │   ├── user.py                 # UserCreate, UserUpdate, UserOut
│   │   ├── organization.py         # OrganizationCreate/Update/Out, OrgMember*
│   │   ├── plan.py                 # PlanCreate/Update/Out, PlanFeature*, PlanWithFeaturesOut
│   │   ├── feature.py              # FeatureCreate/Update/FeatureOut
│   │   ├── subscription.py         # SubscriptionCreate/Out, SubscriptionWithPlanOut, UsageOut
│   │   ├── order.py                # OrderOut, OrderWithTransactionOut, TransactionOut
│   │   └── __init__.py             # Re-exporta todos los schemas
│   └── utils/
│       ├── response.py         # ApiResponse[T], success(), paginated(), empty()
│       ├── pagination.py       # PaginationParams, PaginationDep
│       ├── file_upload.py      # save_upload(), save_uploads()
│       └── dict_utils.py       # Sanitización de dicts (usado por database.py)
├── alembic/
│   ├── versions/
│   │   └── 0001_initial_schema.py  # Migración inicial — las 14 tablas completas
│   └── env.py                      # Configuración Alembic + include_object filter
├── database/
│   └── tables.sql                  # DDL completo de las 14 tablas (referencia)
├── docs/                           # Documentación del template base
├── uploads/                        # Archivos temporales de upload (.gitkeep)
├── main.py                         # Punto de entrada
├── pyproject.toml                  # Dependencias y configuración
└── .env.example                    # Template de variables de entorno
```

## Tablas de Base de Datos (14 tablas)

Orden de creación respetando dependencias FK:

| # | Tabla | Propósito |
|---|-------|-----------|
| 1 | `users` | Administradores del sistema + miembros de orgs |
| 2 | `organizations` | Tenants/clientes que se suscriben a planes |
| 3 | `organization_users` | Relación many-to-many org ↔ user con roles |
| 4 | `plans` | Catálogo de planes con precio y ciclo de facturación |
| 5 | `features` | Catálogo de features (capacidades/límites) |
| 6 | `plan_features` | Asignación de features a planes con límites |
| 7 | `feature_overage_config` | Configuración de cobro por exceso de uso |
| 8 | `feature_tier_pricing` | Precios escalonados por volumen de uso |
| 9 | `orders` | Órdenes comerciales (new/upgrade/downgrade) |
| 10 | `transactions` | Pagos asociados a órdenes |
| 11 | `subscriptions` | Suscripción activa de una org a un plan |
| 12 | `subscription_topups` | Recargas puntuales sobre una suscripción |
| 13 | `overage_records` | Registro de cobros por uso excedido |
| 14 | `usage_records` | Consumo acumulado de features por ciclo |

## Flujo de Suscripción (Crítico)

Cuando una organización se suscribe o cambia de plan, el controller ejecuta 4 pasos atómicos:

```python
# 1. Crear orden en estado pending
order_id = self.order_model.create(org_id, plan_id, order_type, amount, currency)

# 2. Registrar transacción como exitosa (sin pasarela de pago aún)
tx_id = self.tx_model.create(order_id, amount, currency, status="success", gateway="internal")

# 3. Marcar la orden como pagada
self.order_model.update_status(order_id, "paid")

# 4. Crear la suscripción vinculada a orden y transacción
sub = self.sub_model.create(..., id_order=order_id, id_transaction=tx_id)
```

**Reglas de negocio:**
- Una org solo puede tener **una suscripción activa** a la vez.
- Suscribirse al **mismo plan activo** lanza 409.
- Si hay suscripción previa, se **cancela** antes de crear la nueva.
- El `order_type` se determina comparando precios: `new` | `upgrade` | `downgrade`.
- Si el plan tiene `trial_days > 0`: `status='trialing'`, `amount=0`.

## Endpoints Disponibles (v1)

### Públicos (frontend)
| Método | Ruta | Descripción |
|--------|------|-------------|
| `GET` | `/api/v1/plans/` | Lista planes activos con sus features anidadas |
| `GET` | `/api/v1/plans/{slug}` | Detalle de un plan con features |

### Usuarios
| Método | Ruta | Descripción |
|--------|------|-------------|
| `GET` | `/api/v1/users/` | Lista usuarios paginada |
| `GET` | `/api/v1/users/{user_id}` | Detalle de usuario |
| `POST` | `/api/v1/users/` | Crear usuario |
| `PUT` | `/api/v1/users/{user_id}` | Actualizar usuario |
| `DELETE` | `/api/v1/users/{user_id}` | Eliminar usuario |

### Organizaciones
| Método | Ruta | Descripción |
|--------|------|-------------|
| `GET` | `/api/v1/organizations/` | Lista organizaciones paginada |
| `GET` | `/api/v1/organizations/{org_id}` | Detalle de organización |
| `POST` | `/api/v1/organizations/` | Crear organización |
| `PUT` | `/api/v1/organizations/{org_id}` | Actualizar organización |
| `DELETE` | `/api/v1/organizations/{org_id}` | Eliminar organización (soft delete) |
| `GET` | `/api/v1/organizations/{org_id}/members` | Lista miembros |
| `POST` | `/api/v1/organizations/{org_id}/members` | Agregar miembro |
| `PUT` | `/api/v1/organizations/{org_id}/members/{user_id}` | Actualizar rol de miembro |
| `DELETE` | `/api/v1/organizations/{org_id}/members/{user_id}` | Remover miembro |

### Suscripciones
| Método | Ruta | Descripción |
|--------|------|-------------|
| `GET` | `/api/v1/organizations/{org_id}/subscription` | Suscripción activa (con datos del plan) |
| `GET` | `/api/v1/organizations/{org_id}/subscriptions` | Historial de suscripciones |
| `POST` | `/api/v1/organizations/{org_id}/subscription` | Suscribirse a un plan |
| `DELETE` | `/api/v1/organizations/{org_id}/subscription` | Cancelar suscripción activa |
| `GET` | `/api/v1/organizations/{org_id}/subscription/usage` | Uso de features en ciclo activo |

### Órdenes (organización)
| Método | Ruta | Descripción |
|--------|------|-------------|
| `GET` | `/api/v1/organizations/{org_id}/orders` | Órdenes de la organización |
| `GET` | `/api/v1/organizations/{org_id}/orders/{order_id}` | Orden con su transacción |

### Admin — Planes
| Método | Ruta | Descripción |
|--------|------|-------------|
| `GET` | `/api/v1/admin/plans/` | Lista todos los planes |
| `GET` | `/api/v1/admin/plans/{plan_id}` | Detalle de plan |
| `POST` | `/api/v1/admin/plans/` | Crear plan |
| `PUT` | `/api/v1/admin/plans/{plan_id}` | Actualizar plan |
| `DELETE` | `/api/v1/admin/plans/{plan_id}` | Eliminar plan |
| `GET` | `/api/v1/admin/plans/{plan_id}/features` | Features asignadas al plan |
| `POST` | `/api/v1/admin/plans/{plan_id}/features` | Asignar feature a plan |
| `PUT` | `/api/v1/admin/plans/{plan_id}/features/{feature_id}` | Actualizar límite de feature en plan |
| `DELETE` | `/api/v1/admin/plans/{plan_id}/features/{feature_id}` | Remover feature del plan |

### Admin — Features
| Método | Ruta | Descripción |
|--------|------|-------------|
| `GET` | `/api/v1/admin/features/` | Lista features del catálogo |
| `GET` | `/api/v1/admin/features/{feature_id}` | Detalle de feature |
| `POST` | `/api/v1/admin/features/` | Crear feature |
| `PUT` | `/api/v1/admin/features/{feature_id}` | Actualizar feature |
| `DELETE` | `/api/v1/admin/features/{feature_id}` | Eliminar feature |

### Admin — Órdenes
| Método | Ruta | Descripción |
|--------|------|-------------|
| `GET` | `/api/v1/admin/orders/` | Lista todas las órdenes (paginada) |
| `GET` | `/api/v1/admin/orders/{order_id}` | Orden con su transacción |

## Componentes de Infraestructura (heredados del template)

### `app/core/environments.py`

Central de todas las variables de entorno. Al agregar una nueva variable, siempre agregarla aquí y documentarla en `.env.example`.

```python
# App
APP_ENV        # development | production
APP_NAME       # Nombre de la aplicación
SECRET_KEY     # Clave secreta
DOCS_ENABLED   # True/False — habilitar /docs y /redoc

# Logger
LOGGER_LEVEL, LOGGER_MIDDLEWARE_ENABLED, LOGGER_MIDDLEWARE_SHOW_HEADERS
LOGGER_MIDDLEWARE_SHOW_QUERY_PARAMS, LOGGER_MIDDLEWARE_SHOW_BODY
LOGGER_MIDDLEWARE_SHOW_PATH_PARAMS, LOGGER_EXCEPTIONS_ENABLED

# Database
DB_HOST, DB_USER, DB_PASS, DB_NAME, DB_PORT

# CORS
CORS_ORIGINS   # Orígenes separados por coma. "*" para todos

# Rate Limiting
RATE_LIMIT_DEFAULT  # "100/minute", "10/second", "1000/hour"

# Pagination
PAGINATION_MAX_SIZE  # Default 50, hard cap en código: 200

# Request Size
REQUEST_MAX_SIZE_MB  # Default 10
```

### `app/utils/response.py`

```python
from app.utils.response import ApiResponse, success, paginated, empty

return success(data=obj)
return success(data=obj, message="Creado exitosamente")
return paginated(items, total=total, pagination=pagination)
return empty("Eliminado exitosamente")
```

### `app/utils/pagination.py`

```python
from app.utils.pagination import PaginationDep

@router.get("/", response_model=ApiResponse[list[ItemOut]])
async def list_items(pagination: PaginationDep):
    items = model.find_all(limit=pagination.size, offset=pagination.offset)
    total = model.count()
    return paginated(items, total=total, pagination=pagination)
```

### `app/exceptions/`

```python
from app.exceptions import AppHttpException

raise AppHttpException(
    message="Organización no encontrada",
    status_code=404,
    context={"org_id": org_id}  # solo visible en development
)
```

### `app/core/context.py`

```python
from app.core.context import (
    current_http_identifier,  # str — Request ID (16 hex chars)
    current_request_ip,       # str — IP del cliente
    current_request_method,   # str — GET, POST, etc.
    current_request_route,    # str — /organizations/{org_id}
    current_user_id,          # str | None — para establecer desde auth middleware
)
```

## Patrones y Convenciones

### Modelos SQL Directo

Los modelos `*_model.py` usan `execute_query`. Valores de retorno:
- `fetchone=True` → `dict | None`
- `fetchone=False` → `list[dict]`
- Sin fetch (INSERT/UPDATE/DELETE) → `lastrowid` o `rowcount`

**Campos JSON** (ej. `metadata` en TEXT): requieren serialización manual:
```python
import json

# Al leer
if row.get("metadata"):
    row["metadata"] = json.loads(row["metadata"])

# Al escribir
data["metadata"] = json.dumps(data["metadata"])
```

### Formato de Respuestas

**SIEMPRE** usar `ApiResponse[T]` como `response_model`:

```python
# ✅ Correcto
@router.get("/{id}", response_model=ApiResponse[PlanOut])
async def get_plan(id: int):
    return success(data=PlanController().get_plan(id))

# ❌ Incorrecto — rompe el formato estándar
@router.get("/{id}")
async def get_plan(id: int):
    return {"id": 1, "name": "Basic"}
```

### Errores

**SIEMPRE** usar `AppHttpException` en vez de `HTTPException`:

```python
# ✅ Correcto
raise AppHttpException("Plan no encontrado", 404, {"plan_id": plan_id})

# ❌ Incorrecto
raise HTTPException(status_code=404, detail="Not found")
```

### Seguridad SQL

```python
# ✅ SIEMPRE usar parámetros
db.execute_query("SELECT * FROM plans WHERE id = :id", {"id": plan_id})

# ❌ NUNCA concatenar strings — SQL injection
db.execute_query(f"SELECT * FROM plans WHERE id = {plan_id}")
```

### Rate Limiting por Ruta

```python
from fastapi import Request
from app.core.limiter import limiter

@router.post("/subscription")
@limiter.limit("10/minute")
async def subscribe(request: Request, body: SubscriptionCreate):
    # request: Request es REQUERIDO para que SlowAPI funcione
    ...
```

## Nombres de Archivos y Clases

- **Modelos ORM**: `app/models/plan.py` → clase `Plan`
- **Modelos SQL**: `app/models/plan_model.py` → clase `PlanModel`
- **Controladores**: `app/controllers/plan_controller.py` → clase `PlanController`
- **Routes**: `app/routes/v1/plans.py` → variables `router`, `admin_router`, `public_router`
- **Schemas**: `app/schemas/plan.py` → clases `PlanCreate`, `PlanOut`, `PlanWithFeaturesOut`
- **Clases**: `PascalCase`
- **Funciones/variables**: `snake_case`

## Alembic y Migraciones

El proyecto usa un enfoque **híbrido**:
- **ORM** solo para `User` (en `app/models/user.py`) — permite que Alembic haga autogenerate en el futuro para esa tabla.
- **SQL directo** para todas las demás tablas — la migración inicial `0001_initial_schema.py` las crea manualmente.

El filtro `include_object` en `alembic/env.py` evita que autogenerate genere `drop_table` para las tablas SQL-directas.

```bash
# Aplicar migraciones
uv run alembic upgrade head

# Ver estado actual
uv run alembic current

# Crear nueva migración (solo detectará cambios en modelos ORM)
uv run alembic revision --autogenerate -m "descripción"
```

## Tecnologías Clave

- **FastAPI** con sub-app mounting para API versioning
- **SQLAlchemy 2.0** — ORM + SQL directo con pool de conexiones
- **Alembic** — migraciones de base de datos
- **MySQL** con charset `utf8mb4`
- **SlowAPI** — rate limiting por IP
- **Pydantic v2** — validación y serialización
- **uv** — gestor de paquetes ultrarrápido
- **Ruff** — linter y formateador
- **Python 3.13+**

## Comandos Útiles

```bash
# Desarrollo
uv run uvicorn main:app --reload
uv run uvicorn main:app --reload --host 0.0.0.0 --port 8080

# Migraciones
uv run alembic upgrade head
uv run alembic downgrade -1
uv run alembic current
uv run alembic history

# Dependencias
uv add <paquete>
uv remove <paquete>
uv sync
```

## Próximos Pasos

### Autenticación JWT

```bash
uv add python-jose[cryptography] passlib[bcrypt]
```

1. Crear endpoints `/auth/login`, `/auth/register`
2. Crear `AuthMiddleware` que lee JWT y llama `current_user_id.set(user_id)`
3. Registrar middleware en `create_versioned_app()`
4. Reemplazar hash SHA-256 en `users.py` por bcrypt/passlib

### Pasarela de Pago

Actualmente todas las transacciones se crean con `gateway="internal"` y `status="success"` sin validación real. Para integrar un gateway real:
1. Reemplazar el paso 2 del flujo de suscripción con la llamada al gateway
2. Manejar estados intermedios (pending → success/failed)
3. Agregar webhooks para confirmación asíncrona

---

**Nota para Agentes**: Mantén consistencia con la arquitectura existente. Todo endpoint usa `ApiResponse[T]`. Todo error controlado usa `AppHttpException`. El flujo de suscripción siempre crea orden → transacción → suscripción en ese orden.
