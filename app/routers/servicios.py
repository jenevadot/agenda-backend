"""
Router de servicios.
Endpoints para gestión de servicios dentro del contexto de un negocio.
"""
from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import obtener_db
from app.middleware.auth import obtener_usuario_actual
from app.schemas.auth import UsuarioEnToken
from app.schemas.servicio import (
    ServicioActualizar,
    ServicioCrear,
    ServicioRespuesta,
    ServiciosListado,
)
from app.services.negocio_service import NegocioService
from app.services.servicio_service import ServicioService

router = APIRouter(tags=["Servicios"])


@router.get(
    "/negocios/{negocio_id}/servicios",
    response_model=ServiciosListado,
    summary="Listar servicios",
    description="Lista servicios activos de un negocio. Endpoint público."
)
async def listar_servicios(
    negocio_id: UUID,
    pagina: int = Query(1, ge=1, description="Número de página"),
    por_pagina: int = Query(20, ge=1, le=100, description="Items por página"),
    db: AsyncSession = Depends(obtener_db)
) -> ServiciosListado:
    """
    Lista servicios activos del negocio.

    Este endpoint es público y no requiere autenticación.
    Retorna servicios activos con el personal asignado a cada uno.
    """
    service = ServicioService(db)
    return await service.listar_servicios(negocio_id, pagina, por_pagina)


@router.get(
    "/negocios/{negocio_id}/servicios/{servicio_id}",
    response_model=ServicioRespuesta,
    summary="Obtener servicio",
    description="Obtiene detalle de un servicio específico. Endpoint público."
)
async def obtener_servicio(
    negocio_id: UUID,
    servicio_id: UUID,
    db: AsyncSession = Depends(obtener_db)
) -> ServicioRespuesta:
    """
    Obtiene información detallada de un servicio.

    Este endpoint es público y no requiere autenticación.
    Incluye la lista de personal calificado para el servicio.
    """
    service = ServicioService(db)
    return await service.obtener_por_id_con_personal(servicio_id)


@router.post(
    "/negocios/{negocio_id}/servicios",
    response_model=ServicioRespuesta,
    status_code=status.HTTP_201_CREATED,
    summary="Crear servicio",
    description="Crea un nuevo servicio. Solo el dueño del negocio."
)
async def crear_servicio(
    negocio_id: UUID,
    datos: ServicioCrear,
    usuario: UsuarioEnToken = Depends(obtener_usuario_actual),
    db: AsyncSession = Depends(obtener_db)
) -> ServicioRespuesta:
    """
    Crea un nuevo servicio para el negocio.

    Solo el dueño del negocio puede crear servicios.
    Opcionalmente se puede asignar personal calificado al momento de crear.
    """
    # Verificar que el usuario es dueño del negocio
    negocio_service = NegocioService(db)
    await negocio_service.verificar_dueno(negocio_id, usuario.id)

    service = ServicioService(db)
    return await service.crear_servicio(negocio_id, datos)


@router.put(
    "/negocios/{negocio_id}/servicios/{servicio_id}",
    response_model=ServicioRespuesta,
    summary="Actualizar servicio",
    description="Actualiza un servicio existente. Solo el dueño del negocio."
)
async def actualizar_servicio(
    negocio_id: UUID,
    servicio_id: UUID,
    datos: ServicioActualizar,
    usuario: UsuarioEnToken = Depends(obtener_usuario_actual),
    db: AsyncSession = Depends(obtener_db)
) -> ServicioRespuesta:
    """
    Actualiza un servicio existente.

    Solo el dueño del negocio puede actualizar servicios.
    Si se proporciona personal_ids, se reemplaza la asignación completa.
    """
    # Verificar que el usuario es dueño del negocio
    negocio_service = NegocioService(db)
    await negocio_service.verificar_dueno(negocio_id, usuario.id)

    service = ServicioService(db)
    return await service.actualizar_servicio(servicio_id, datos, negocio_id)


@router.delete(
    "/negocios/{negocio_id}/servicios/{servicio_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Desactivar servicio",
    description="Desactiva un servicio (soft delete). Solo el dueño del negocio."
)
async def desactivar_servicio(
    negocio_id: UUID,
    servicio_id: UUID,
    usuario: UsuarioEnToken = Depends(obtener_usuario_actual),
    db: AsyncSession = Depends(obtener_db)
) -> None:
    """
    Desactiva un servicio (soft delete).

    Solo el dueño del negocio puede desactivar servicios.
    El servicio no se elimina físicamente, solo se marca como inactivo.
    """
    # Verificar que el usuario es dueño del negocio
    negocio_service = NegocioService(db)
    await negocio_service.verificar_dueno(negocio_id, usuario.id)

    service = ServicioService(db)
    await service.desactivar_servicio(servicio_id, negocio_id)
