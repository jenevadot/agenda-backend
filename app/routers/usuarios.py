"""
Router de usuarios.
Endpoints para gestión de perfil y preferencias del usuario autenticado.
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import obtener_db
from app.middleware.auth import obtener_usuario_actual
from app.schemas.auth import UsuarioEnToken, UsuarioRespuesta
from app.schemas.preferencias import PreferenciasCrear, PreferenciasRespuesta
from app.schemas.usuario import PerfilActualizar
from app.services.usuario_service import UsuarioService

router = APIRouter(prefix="/usuarios/me", tags=["Usuarios"])


@router.get(
    "",
    response_model=UsuarioRespuesta,
    summary="Obtener mi perfil",
    description="Retorna los datos del perfil del usuario autenticado",
    responses={
        200: {"description": "Datos del perfil"},
        401: {"description": "Token inválido o expirado"},
    }
)
async def obtener_mi_perfil(
    usuario_actual: UsuarioEnToken = Depends(obtener_usuario_actual),
    db: AsyncSession = Depends(obtener_db)
) -> UsuarioRespuesta:
    """Obtiene el perfil del usuario autenticado."""
    service = UsuarioService(db)
    usuario = await service.obtener_por_id(usuario_actual.id)
    return UsuarioRespuesta(
        id=usuario.id,
        email=usuario.email,
        nombre_completo=usuario.nombre_completo,
        telefono=usuario.telefono,
        rol=usuario.rol.value,
        creado_en=usuario.creado_en,
    )


@router.put(
    "",
    response_model=UsuarioRespuesta,
    summary="Actualizar mi perfil",
    description="Actualiza nombre completo y/o teléfono del usuario autenticado",
    responses={
        200: {"description": "Perfil actualizado"},
        401: {"description": "Token inválido o expirado"},
        422: {"description": "Error de validación en los datos"},
    }
)
async def actualizar_mi_perfil(
    datos: PerfilActualizar,
    usuario_actual: UsuarioEnToken = Depends(obtener_usuario_actual),
    db: AsyncSession = Depends(obtener_db)
) -> UsuarioRespuesta:
    """Actualiza el perfil del usuario autenticado."""
    service = UsuarioService(db)
    usuario = await service.actualizar_perfil(usuario_actual.id, datos)
    return UsuarioRespuesta(
        id=usuario.id,
        email=usuario.email,
        nombre_completo=usuario.nombre_completo,
        telefono=usuario.telefono,
        rol=usuario.rol.value,
        creado_en=usuario.creado_en,
    )


@router.get(
    "/preferencias",
    response_model=PreferenciasRespuesta,
    summary="Obtener mis preferencias",
    description="Retorna las preferencias del usuario autenticado",
    responses={
        200: {"description": "Preferencias del usuario"},
        401: {"description": "Token inválido o expirado"},
        404: {"description": "El usuario no tiene preferencias configuradas"},
    }
)
async def obtener_mis_preferencias(
    usuario_actual: UsuarioEnToken = Depends(obtener_usuario_actual),
    db: AsyncSession = Depends(obtener_db)
) -> PreferenciasRespuesta:
    """Obtiene las preferencias del usuario autenticado."""
    service = UsuarioService(db)
    preferencias = await service.obtener_preferencias(usuario_actual.id)
    if preferencias is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="El usuario no tiene preferencias configuradas"
        )
    return PreferenciasRespuesta.model_validate(preferencias)


@router.put(
    "/preferencias",
    response_model=PreferenciasRespuesta,
    summary="Guardar mis preferencias",
    description="Crea o reemplaza las preferencias del usuario autenticado",
    responses={
        200: {"description": "Preferencias guardadas"},
        401: {"description": "Token inválido o expirado"},
        422: {"description": "Error de validación en los datos"},
    }
)
async def guardar_mis_preferencias(
    datos: PreferenciasCrear,
    usuario_actual: UsuarioEnToken = Depends(obtener_usuario_actual),
    db: AsyncSession = Depends(obtener_db)
) -> PreferenciasRespuesta:
    """Crea o reemplaza las preferencias del usuario autenticado."""
    service = UsuarioService(db)
    preferencias = await service.upsert_preferencias(usuario_actual.id, datos)
    return PreferenciasRespuesta.model_validate(preferencias)
