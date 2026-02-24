"""
Middleware de autenticación JWT.
Proporciona dependencias para proteger endpoints y verificar roles.
"""
from typing import List, Optional

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.database import obtener_db
from app.excepciones import ErrorNoAutorizado
from app.schemas.auth import UsuarioEnToken
from app.services.auth_service import AuthService
from app.models import Usuario

# Esquema de seguridad Bearer
security = HTTPBearer()
security_opcional = HTTPBearer(auto_error=False)


async def obtener_usuario_actual(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: AsyncSession = Depends(obtener_db)
) -> UsuarioEnToken:
    """
    Extrae y valida el token JWT del header Authorization.

    El token debe enviarse en el header como:
    Authorization: Bearer <token>

    Args:
        credentials: Credenciales extraídas del header Authorization
        db: Sesión de base de datos

    Returns:
        UsuarioEnToken con los datos del usuario autenticado

    Raises:
        HTTPException 401: Si el token es inválido, expirado o ausente
    """
    token = credentials.credentials
    auth_service = AuthService(db)

    try:
        return await auth_service.obtener_usuario_actual(token)
    except ErrorNoAutorizado:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token inválido o expirado",
            headers={"WWW-Authenticate": "Bearer"}
        )


def requerir_rol(roles_permitidos: List[str]):
    """
    Crea una dependencia que verifica si el usuario tiene uno de los roles permitidos.

    Uso:
        @router.post("/admin")
        async def admin_endpoint(usuario: UsuarioEnToken = Depends(requerir_rol(["dueno_negocio"]))):
            ...

    Args:
        roles_permitidos: Lista de roles que pueden acceder al endpoint

    Returns:
        Función dependencia que valida el rol del usuario
    """
    async def verificar_rol(
        usuario: UsuarioEnToken = Depends(obtener_usuario_actual)
    ) -> UsuarioEnToken:
        if usuario.rol not in roles_permitidos:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="No tiene permisos para esta operación"
            )
        return usuario
    return verificar_rol


# Shortcuts para roles comunes
requerir_cliente = requerir_rol(["cliente", "dueno_negocio"])
"""Permite acceso a clientes y dueños de negocio."""

requerir_dueno = requerir_rol(["dueno_negocio"])
"""Solo permite acceso a dueños de negocio."""


async def obtener_usuario_actual_opcional(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security_opcional),
    db: AsyncSession = Depends(obtener_db)
) -> Optional[Usuario]:
    """
    Extrae y valida el token JWT opcionalmente.

    Retorna el usuario si el token es válido, None si no se proporciona token.
    Útil para endpoints que pueden ser accedidos por usuarios autenticados o anónimos.

    Args:
        credentials: Credenciales extraídas del header Authorization (opcional)
        db: Sesión de base de datos

    Returns:
        Usuario si está autenticado, None si no hay token

    Raises:
        HTTPException 401: Si el token es inválido o expirado (pero fue proporcionado)
    """
    if not credentials:
        return None

    token = credentials.credentials
    auth_service = AuthService(db)

    try:
        usuario_token = await auth_service.obtener_usuario_actual(token)
        # Obtener el modelo Usuario completo desde la BD
        result = await db.execute(
            select(Usuario).where(Usuario.id == usuario_token.id)
        )
        return result.scalar_one_or_none()
    except ErrorNoAutorizado:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token inválido o expirado",
            headers={"WWW-Authenticate": "Bearer"}
        )
