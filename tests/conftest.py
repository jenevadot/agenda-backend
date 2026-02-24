"""
Configuración de pytest y fixtures compartidos.
Proporciona configuración de base de datos de prueba y cliente HTTP.
"""
import os
import pytest
import pytest_asyncio
from typing import AsyncGenerator
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.pool import StaticPool
from httpx import AsyncClient, ASGITransport

# Configurar variables de entorno para pruebas antes de importar la app
os.environ.setdefault("DATABASE_URL", "sqlite+aiosqlite:///:memory:")
os.environ.setdefault("JWT_CLAVE_SECRETA", "test-secret-key-for-testing")
os.environ.setdefault("JWT_ALGORITMO", "HS256")
os.environ.setdefault("JWT_HORAS_EXPIRACION", "24")
os.environ.setdefault("CORS_ORIGINS", "http://localhost:5173")
os.environ.setdefault("DEBUG", "true")
os.environ.setdefault("ENTORNO", "test")

from app.main import app
from app.database import Base, obtener_db


# URL de base de datos para pruebas (SQLite en memoria)
TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"


@pytest_asyncio.fixture(scope="function")
async def db_engine():
    """Crea motor de base de datos para pruebas."""
    engine = create_async_engine(
        TEST_DATABASE_URL,
        echo=False,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool
    )

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    yield engine

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)

    await engine.dispose()


@pytest_asyncio.fixture(scope="function")
async def db_session(db_engine) -> AsyncGenerator[AsyncSession, None]:
    """Crea una sesión de base de datos para pruebas."""
    async_session_factory = async_sessionmaker(
        db_engine,
        class_=AsyncSession,
        expire_on_commit=False
    )

    async with async_session_factory() as session:
        yield session


@pytest_asyncio.fixture(scope="function")
async def cliente_async(db_session) -> AsyncGenerator[AsyncClient, None]:
    """Cliente HTTP asíncrono para pruebas de API."""

    async def override_get_db():
        yield db_session

    app.dependency_overrides[obtener_db] = override_get_db

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield client

    app.dependency_overrides.clear()


@pytest.fixture
def usuario_datos_registro():
    """Fixture con datos de registro de usuario de prueba."""
    return {
        "email": "test@example.com",
        "contrasena": "ContraseñaSegura123",
        "nombre_completo": "Usuario Test",
        "telefono": "987654321"
    }


@pytest.fixture
def usuario_datos_login():
    """Fixture con datos de login de usuario de prueba."""
    return {
        "email": "test@example.com",
        "contrasena": "ContraseñaSegura123"
    }
