"""
Utilidades para manejo de idempotencia en solicitudes.
"""
import hashlib
import json
from datetime import datetime
from typing import Any, Dict

from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.utils.tiempo import ahora_lima


def calcular_hash_solicitud(body: Dict[str, Any]) -> str:
    """
    Genera un hash SHA-256 del cuerpo de la solicitud.

    El body se serializa a JSON con keys ordenadas para garantizar
    que solicitudes identicas produzcan el mismo hash.

    Args:
        body: Diccionario con el cuerpo de la solicitud

    Returns:
        Hash SHA-256 en formato hexadecimal
    """
    # Serializar con keys ordenadas y convertir datetimes a string
    serializado = json.dumps(body, sort_keys=True, default=str)
    return hashlib.sha256(serializado.encode('utf-8')).hexdigest()


async def limpiar_claves_idempotencia_expiradas(
    db: AsyncSession,
    modelo_idempotencia: Any
) -> int:
    """
    Elimina registros de idempotencia vencidos de la base de datos.

    Esta funcion se ejecuta inline antes de insertar una nueva clave
    para mantener la tabla limpia.

    Args:
        db: Sesion de base de datos async
        modelo_idempotencia: Modelo SQLAlchemy de la tabla de idempotencia

    Returns:
        Numero de registros eliminados
    """
    ahora = ahora_lima()

    # Eliminar registros donde expira_en < ahora
    stmt = delete(modelo_idempotencia).where(
        modelo_idempotencia.expira_en < ahora
    )

    result = await db.execute(stmt)
    await db.commit()

    return result.rowcount or 0
