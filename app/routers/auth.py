"""
Router de autenticación.
Endpoints para registro de usuarios e inicio de sesión.
"""
from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import obtener_db
from app.middleware.auth import obtener_usuario_actual
from app.schemas.auth import (
    LoginRespuesta,
    TokenRespuesta,
    UsuarioEnToken,
    UsuarioLogin,
    UsuarioRegistrar,
    UsuarioRespuesta,
)
from app.services.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=["Autenticación"])


@router.post(
    "/registrar",
    response_model=UsuarioRespuesta,
    status_code=status.HTTP_201_CREATED,
    summary="Registrar nuevo usuario",
    description="Crea una nueva cuenta de usuario con rol 'cliente'",
    responses={
        201: {"description": "Usuario registrado exitosamente"},
        409: {"description": "El email ya está registrado"},
        422: {"description": "Error de validación en los datos de entrada"},
    }
)
async def registrar(
    datos: UsuarioRegistrar,
    db: AsyncSession = Depends(obtener_db)
) -> UsuarioRespuesta:
    """
    Registra un nuevo usuario en el sistema.

    - **email**: Email único del usuario (formato RFC 5322)
    - **contrasena**: Mínimo 8 caracteres, una mayúscula, una minúscula, un número
    - **nombre_completo**: Nombre completo del usuario (2-255 caracteres)
    - **telefono**: Teléfono peruano (9 dígitos comenzando con 9)

    El usuario se crea con rol 'cliente' por defecto.
    """
    auth_service = AuthService(db)
    usuario = await auth_service.registrar_usuario(datos)
    return UsuarioRespuesta(
        id=usuario.id,
        email=usuario.email,
        nombre_completo=usuario.nombre_completo,
        telefono=usuario.telefono,
        rol=usuario.rol.value,
        creado_en=usuario.creado_en
    )


@router.post(
    "/login",
    response_model=LoginRespuesta,
    summary="Iniciar sesión",
    description="Autentica usuario y retorna token JWT con datos de usuario",
    responses={
        200: {"description": "Login exitoso, retorna usuario y token JWT"},
        401: {"description": "Credenciales inválidas o usuario inactivo"},
        422: {"description": "Error de validación en los datos de entrada"},
    }
)
async def login(
    datos: UsuarioLogin,
    db: AsyncSession = Depends(obtener_db)
) -> LoginRespuesta:
    """
    Autentica al usuario y retorna un token JWT junto con los datos del usuario.

    El token debe incluirse en el header Authorization de solicitudes posteriores:
    `Authorization: Bearer <token>`

    El token expira después de 24 horas.

    - **email**: Email del usuario registrado
    - **contrasena**: Contraseña del usuario
    """
    auth_service = AuthService(db)
    return await auth_service.autenticar_usuario(datos)


@router.get(
    "/me",
    response_model=UsuarioRespuesta,
    summary="Obtener perfil del usuario actual",
    description="Retorna los datos del usuario autenticado",
    responses={
        200: {"description": "Datos del usuario"},
        401: {"description": "Token inválido o expirado"},
    }
)
async def obtener_perfil(
    usuario_actual: UsuarioEnToken = Depends(obtener_usuario_actual),
    db: AsyncSession = Depends(obtener_db)
) -> UsuarioRespuesta:
    """
    Obtiene los datos del usuario autenticado.

    Requiere un token JWT válido en el header Authorization.
    """
    auth_service = AuthService(db)
    usuario = await auth_service.obtener_usuario_por_id(usuario_actual.id)
    return UsuarioRespuesta(
        id=usuario.id,
        email=usuario.email,
        nombre_completo=usuario.nombre_completo,
        telefono=usuario.telefono,
        rol=usuario.rol.value,
        creado_en=usuario.creado_en
    )
