"""
Utilidades de seguridad: hashing de contraseñas y manejo de JWT.
"""
from datetime import timedelta
from typing import Any, Dict

from jose import jwt, JWTError
from passlib.context import CryptContext

from app.config import configuracion
from app.utils.tiempo import ahora_lima

# Contexto para hashing con bcrypt
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hashear_contrasena(contrasena: str) -> str:
    """
    Hashea una contraseña usando bcrypt con factor de trabajo 12.

    Args:
        contrasena: Contraseña en texto plano

    Returns:
        Hash de la contraseña
    """
    return pwd_context.hash(contrasena)


def verificar_contrasena(contrasena_plana: str, contrasena_hash: str) -> bool:
    """
    Verifica si una contraseña coincide con su hash.

    Args:
        contrasena_plana: Contraseña en texto plano
        contrasena_hash: Hash almacenado

    Returns:
        True si coincide, False en caso contrario
    """
    return pwd_context.verify(contrasena_plana, contrasena_hash)


def crear_token_acceso(data: Dict[str, Any]) -> str:
    """
    Genera un token JWT con los datos proporcionados.

    Args:
        data: Diccionario con claims del token (user_id, email, rol)

    Returns:
        Token JWT codificado
    """
    to_encode = data.copy()
    expire = ahora_lima() + timedelta(hours=configuracion.JWT_HORAS_EXPIRACION)
    to_encode.update({"exp": expire})

    return jwt.encode(
        to_encode,
        configuracion.JWT_CLAVE_SECRETA,
        algorithm=configuracion.JWT_ALGORITMO
    )


def decodificar_token_acceso(token: str) -> Dict[str, Any]:
    """
    Decodifica y valida un token JWT.

    Args:
        token: Token JWT a decodificar

    Returns:
        Diccionario con los claims del token

    Raises:
        JWTError: Si el token es invalido o ha expirado
    """
    return jwt.decode(
        token,
        configuracion.JWT_CLAVE_SECRETA,
        algorithms=[configuracion.JWT_ALGORITMO]
    )
