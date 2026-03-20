from fastapi import APIRouter

from app.routes.v1 import test
from app.routes.v1.features import router as features_router
from app.routes.v1.orders import admin_router as orders_admin_router
from app.routes.v1.orders import org_router as orders_org_router
from app.routes.v1.organizations import router as organizations_router
from app.routes.v1.plans import admin_router as plans_admin_router
from app.routes.v1.plans import public_router as plans_public_router
from app.routes.v1.subscriptions import router as subscriptions_router
from app.routes.v1.users import router as users_router

router = APIRouter()

# Rutas de ejemplo / testing
router.include_router(test.router)

# Usuarios
router.include_router(users_router)

# Organizaciones y sus miembros
router.include_router(organizations_router)

# Suscripciones y uso (montado sobre /organizations/{org_id}/...)
router.include_router(subscriptions_router)

# Órdenes por organización
router.include_router(orders_org_router)

# Planes públicos (para el frontend)
router.include_router(plans_public_router)

# Planes admin + features del plan
router.include_router(plans_admin_router)

# Features (catálogo admin)
router.include_router(features_router)

# Órdenes admin
router.include_router(orders_admin_router)
