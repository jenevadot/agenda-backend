"""
Punto de entrada de la aplicacion FastAPI.
"""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import configuracion
from app.middleware.manejador_errores import registrar_manejadores_excepciones
from app.routers import auth_router, negocios_router, servicios_router, personal_router, disponibilidad_router, citas_router, usuarios_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan context manager for startup/shutdown events."""
    # Startup: no auto-seed, manual insertion only
    yield
    # Shutdown: cleanup if needed


app = FastAPI(
    title="Agenda Salon API",
    description="API REST para sistema de agenda de salones de belleza",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# Configurar CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=configuracion.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Registrar manejadores de excepciones
registrar_manejadores_excepciones(app)

# Registrar routers
# IMPORTANT: Register specific routes BEFORE catch-all routes
# Routers with full paths (servicios, personal, disponibilidad, citas) must be registered
# before negocios_router which has a catch-all /{negocio_id} pattern
app.include_router(auth_router, prefix="/api/v1")
app.include_router(servicios_router, prefix="/api/v1")
app.include_router(personal_router, prefix="/api/v1")
app.include_router(disponibilidad_router, prefix="/api/v1")
app.include_router(citas_router, prefix="/api/v1")
app.include_router(usuarios_router, prefix="/api/v1")
# Register negocios_router last (has catch-all /{negocio_id} pattern)
app.include_router(negocios_router, prefix="/api/v1")


@app.get("/health", tags=["Health"])
async def health_check():
    """Endpoint de verificacion de salud del servicio"""
    return {"status": "ok"}
