"""
Configuracion de base de datos con SQLAlchemy async.
Conexion a PostgreSQL usando asyncpg driver.
"""
from typing import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import declarative_base, sessionmaker
from sqlalchemy import text

from app.config import configuracion

# Crear engine async con pool de conexiones
# Pool: 5 conexiones base + 15 overflow = 20 max
engine = create_async_engine(
    configuracion.DATABASE_URL,
    pool_size=5,
    max_overflow=15,
    pool_pre_ping=True,  # Verificar conexiones antes de usar
    echo=configuracion.DEBUG,  # Log de queries en modo debug
)

# Session factory para crear sesiones async
AsyncSessionLocal = sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,  # Evitar re-queries despues de commit
    autocommit=False,
    autoflush=False,
)

# Clase base para todos los modelos ORM
Base = declarative_base()


async def obtener_db() -> AsyncGenerator[AsyncSession, None]:
    """
    Dependency para inyectar sesion de base de datos en endpoints.

    Uso:
        @app.get("/items")
        async def get_items(db: AsyncSession = Depends(obtener_db)):
            ...

    Yields:
        Sesion async de SQLAlchemy
    """
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()


async def verificar_conexion_db() -> bool:
    """
    Verifica que la conexion a la base de datos funciona.

    Returns:
        True si la conexion es exitosa

    Raises:
        Exception si hay error de conexion
    """
    async with engine.begin() as conn:
        await conn.execute(text("SELECT 1"))
    return True
