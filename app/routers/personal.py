"""
Router de personal.
Endpoints para gestión de personal (empleados) dentro del contexto de un negocio.
"""
from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import obtener_db
from app.middleware.auth import obtener_usuario_actual
from app.schemas.auth import UsuarioEnToken
from app.schemas.personal import (
    PersonalActualizar,
    PersonalCrear,
    PersonalListado,
    PersonalRespuesta,
)
from app.services.negocio_service import NegocioService
from app.services.personal_service import PersonalService

router = APIRouter(tags=["Personal"])


@router.get(
    "/negocios/{negocio_id}/personal",
    response_model=PersonalListado,
    summary="Listar personal",
    description="Lista el personal activo de un negocio. Endpoint público."
)
async def listar_personal(
    negocio_id: UUID,
    db: AsyncSession = Depends(obtener_db)
) -> PersonalListado:
    """
    Lista el personal activo del negocio.

    Este endpoint es público y no requiere autenticación.
    Retorna personal activo con los servicios asignados a cada uno.
    """
    service = PersonalService(db)
    items = await service.listar_personal(negocio_id)
    return PersonalListado(items=items, total=len(items))


@router.get(
    "/negocios/{negocio_id}/personal/{personal_id}",
    response_model=PersonalRespuesta,
    summary="Obtener personal",
    description="Obtiene detalle de un miembro del personal. Endpoint público."
)
async def obtener_personal(
    negocio_id: UUID,
    personal_id: UUID,
    db: AsyncSession = Depends(obtener_db)
) -> PersonalRespuesta:
    """
    Obtiene información detallada de un miembro del personal.

    Este endpoint es público y no requiere autenticación.
    Incluye la lista de servicios para los que está calificado.
    """
    service = PersonalService(db)
    return await service.obtener_por_id_con_servicios(personal_id)


@router.post(
    "/negocios/{negocio_id}/personal",
    response_model=PersonalRespuesta,
    status_code=status.HTTP_201_CREATED,
    summary="Crear personal",
    description="Crea un nuevo miembro del personal. Solo el dueño del negocio."
)
async def crear_personal(
    negocio_id: UUID,
    datos: PersonalCrear,
    usuario: UsuarioEnToken = Depends(obtener_usuario_actual),
    db: AsyncSession = Depends(obtener_db)
) -> PersonalRespuesta:
    """
    Crea un nuevo miembro del personal para el negocio.

    Solo el dueño del negocio puede crear personal.
    El email debe ser único dentro del negocio.
    """
    # Verificar que el usuario es dueño del negocio
    negocio_service = NegocioService(db)
    await negocio_service.verificar_dueno(negocio_id, usuario.id)

    service = PersonalService(db)
    return await service.crear_personal(negocio_id, datos)


@router.put(
    "/negocios/{negocio_id}/personal/{personal_id}",
    response_model=PersonalRespuesta,
    summary="Actualizar personal",
    description="Actualiza un miembro del personal. Solo el dueño del negocio."
)
async def actualizar_personal(
    negocio_id: UUID,
    personal_id: UUID,
    datos: PersonalActualizar,
    usuario: UsuarioEnToken = Depends(obtener_usuario_actual),
    db: AsyncSession = Depends(obtener_db)
) -> PersonalRespuesta:
    """
    Actualiza un miembro del personal.

    Solo el dueño del negocio puede actualizar el personal.
    Si se cambia el email, se valida que sea único en el negocio.
    """
    # Verificar que el usuario es dueño del negocio
    negocio_service = NegocioService(db)
    await negocio_service.verificar_dueno(negocio_id, usuario.id)

    service = PersonalService(db)
    return await service.actualizar_personal(personal_id, datos, negocio_id)


@router.delete(
    "/negocios/{negocio_id}/personal/{personal_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Desactivar personal",
    description="Desactiva un miembro del personal (soft delete). Solo el dueño del negocio."
)
async def desactivar_personal(
    negocio_id: UUID,
    personal_id: UUID,
    usuario: UsuarioEnToken = Depends(obtener_usuario_actual),
    db: AsyncSession = Depends(obtener_db)
) -> None:
    """
    Desactiva un miembro del personal (soft delete).

    Solo el dueño del negocio puede desactivar personal.
    El personal no se elimina físicamente, solo se marca como inactivo.
    """
    # Verificar que el usuario es dueño del negocio
    negocio_service = NegocioService(db)
    await negocio_service.verificar_dueno(negocio_id, usuario.id)

    service = PersonalService(db)
    await service.desactivar_personal(personal_id, negocio_id)
