"""
Routers de la API
"""
from app.routers.auth import router as auth_router
from app.routers.negocios import router as negocios_router
from app.routers.servicios import router as servicios_router
from app.routers.personal import router as personal_router
from app.routers.disponibilidad import router as disponibilidad_router
from app.routers.citas import router as citas_router
from app.routers.usuarios import router as usuarios_router

__all__ = [
    "auth_router",
    "negocios_router",
    "servicios_router",
    "personal_router",
    "disponibilidad_router",
    "citas_router",
    "usuarios_router",
]
