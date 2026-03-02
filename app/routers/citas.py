"""
Router de citas.
Endpoints para crear, consultar y gestionar citas.
"""
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Header, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import obtener_db
from app.middleware.auth import obtener_usuario_actual, obtener_usuario_actual_opcional
from app.models import Usuario
from app.schemas.auth import UsuarioEnToken
from app.services.cita_service import CitaService
from app.services.feedback_service import FeedbackService
from app.schemas.cita import (
    CitaCrear,
    CitaEditar,
    CitaConfirmarEdicion,
    CitaRespuesta,
    CitasListaRespuesta,
    CitasNegocioListaRespuesta,
    FeedbackCrear,
    FeedbackRespuesta,
)
from app.excepciones import ErrorValidacion, ErrorProhibido, ErrorNoEncontrado

router = APIRouter(tags=["Citas"])


# ==========================================================
# Endpoints de citas bajo contexto de negocio
# ==========================================================

@router.post(
    "/negocios/{negocio_id}/citas",
    response_model=CitaRespuesta,
    status_code=status.HTTP_201_CREATED,
    summary="Crear cita",
    description="Crea una nueva cita/reserva para un servicio"
)
async def crear_cita(
    negocio_id: UUID,
    datos: CitaCrear,
    idempotency_key: str = Header(
        ...,
        alias="Idempotency-Key",
        description="Clave única de idempotencia (UUID v4)"
    ),
    db: AsyncSession = Depends(obtener_db),
    usuario: Optional[Usuario] = Depends(obtener_usuario_actual_opcional)
):
    """
    Crea una nueva cita para un servicio.

    **Idempotencia:** Se requiere el header `Idempotency-Key` con un UUID único.
    Si la solicitud se repite con la misma clave e idénticos datos,
    se retorna la respuesta original (previene doble reserva por reintentos).

    **Asignación de personal:**
    - Si se especifica `personal_id`, se asigna ese personal específico.
    - Si no se especifica, se asigna automáticamente al personal con menos
      citas ese día (balanceo de carga).

    **Validaciones:**
    - El servicio debe existir y pertenecer al negocio.
    - El personal (si se especifica) debe poder realizar el servicio.
    - El slot debe estar disponible (no solapamiento con otras citas).
    """
    if not idempotency_key:
        raise ErrorValidacion("Header Idempotency-Key es requerido")

    service = CitaService(db)
    respuesta, _ = await service.crear_cita(
        negocio_id=negocio_id,
        datos=datos,
        clave_idempotencia=idempotency_key,
        usuario_id=usuario.id if usuario else None
    )
    return respuesta


@router.get(
    "/negocios/{negocio_id}/citas/{cita_id}",
    response_model=CitaRespuesta,
    summary="Obtener cita",
    description="Obtiene los detalles de una cita específica"
)
async def obtener_cita(
    negocio_id: UUID,
    cita_id: UUID,
    db: AsyncSession = Depends(obtener_db),
    usuario: Optional[UsuarioEnToken] = Depends(obtener_usuario_actual_opcional)
):
    """
    Obtiene información completa de una cita.

    Incluye información del servicio, personal y negocio.
    """
    service = CitaService(db)
    cita = await service.obtener_cita(cita_id, negocio_id)

    # Verificar acceso si hay usuario autenticado
    if usuario:
        es_dueno = await service.verificar_es_dueno(negocio_id, usuario.id)
        if not es_dueno and cita.usuario_id != usuario.id:
            raise ErrorProhibido("No tiene acceso a esta cita")

    return service._cita_a_respuesta(cita)


@router.delete(
    "/negocios/{negocio_id}/citas/{cita_id}",
    response_model=CitaRespuesta,
    summary="Cancelar cita",
    description="Cancela una cita existente"
)
async def cancelar_cita(
    negocio_id: UUID,
    cita_id: UUID,
    db: AsyncSession = Depends(obtener_db),
    usuario: UsuarioEnToken = Depends(obtener_usuario_actual)
):
    """
    Cancela una cita existente.

    Solo el cliente que creó la cita o el dueño del negocio pueden cancelar.
    La cita debe estar en estado 'confirmada' o 'pendiente_actualizacion'.

    **Nota:** Si faltan menos de 2 horas para la cita, la cancelación
    se permite pero se registra como cancelación tardía.
    """
    service = CitaService(db)
    es_dueno = await service.verificar_es_dueno(negocio_id, usuario.id)

    cita = await service.cancelar_cita_con_validacion(
        cita_id=cita_id,
        negocio_id=negocio_id,
        usuario_id=usuario.id,
        es_dueno=es_dueno
    )
    return service._cita_a_respuesta(cita)


@router.put(
    "/negocios/{negocio_id}/citas/{cita_id}",
    response_model=CitaRespuesta,
    summary="Iniciar edición de cita",
    description="Inicia el proceso de edición de una cita"
)
async def editar_cita(
    negocio_id: UUID,
    cita_id: UUID,
    datos: CitaEditar,
    db: AsyncSession = Depends(obtener_db),
    usuario: UsuarioEnToken = Depends(obtener_usuario_actual)
):
    """
    Inicia el proceso de edición de una cita.

    Cambia el estado a `pendiente_actualizacion` y valida que el nuevo
    slot esté disponible. El slot original se mantiene reservado hasta
    confirmar o cancelar la edición.

    **Flujo de edición:**
    1. Llamar a este endpoint para iniciar edición
    2. Llamar a POST .../confirmar para aplicar cambios
    3. O llamar a DELETE .../edicion para cancelar y revertir
    """
    service = CitaService(db)
    fecha_hora_str = datos.fecha_hora_cita.isoformat() if datos.fecha_hora_cita else None

    cita = await service.iniciar_edicion(
        cita_id=cita_id,
        negocio_id=negocio_id,
        usuario_id=usuario.id,
        nueva_fecha_hora=fecha_hora_str,
        nuevo_personal_id=datos.personal_id
    )
    return service._cita_a_respuesta(cita)


@router.post(
    "/negocios/{negocio_id}/citas/{cita_id}/confirmar",
    response_model=CitaRespuesta,
    summary="Confirmar edición de cita",
    description="Confirma los cambios de una edición en progreso"
)
async def confirmar_edicion(
    negocio_id: UUID,
    cita_id: UUID,
    datos: CitaConfirmarEdicion,
    db: AsyncSession = Depends(obtener_db),
    usuario: UsuarioEnToken = Depends(obtener_usuario_actual)
):
    """
    Confirma la edición de una cita.

    Actualiza la fecha/hora y opcionalmente el personal asignado.
    La cita debe estar en estado `pendiente_actualizacion`.

    **Importante:** El slot es re-validado antes de confirmar.
    Si el slot ya no está disponible, retorna error 409.
    """
    service = CitaService(db)
    cita = await service.confirmar_edicion(
        cita_id=cita_id,
        negocio_id=negocio_id,
        usuario_id=usuario.id,
        nueva_fecha_hora=datos.fecha_hora_cita.isoformat(),
        nuevo_personal_id=datos.personal_id
    )
    return service._cita_a_respuesta(cita)


@router.delete(
    "/negocios/{negocio_id}/citas/{cita_id}/edicion",
    response_model=CitaRespuesta,
    summary="Cancelar edición de cita",
    description="Cancela el proceso de edición y revierte al estado confirmado"
)
async def cancelar_edicion(
    negocio_id: UUID,
    cita_id: UUID,
    db: AsyncSession = Depends(obtener_db),
    usuario: UsuarioEnToken = Depends(obtener_usuario_actual)
):
    """
    Cancela el proceso de edición de una cita.

    Revierte la cita al estado `confirmada` sin modificar fecha ni personal.
    La cita debe estar en estado `pendiente_actualizacion`.
    """
    service = CitaService(db)
    cita = await service.cancelar_edicion(
        cita_id=cita_id,
        negocio_id=negocio_id,
        usuario_id=usuario.id
    )
    return service._cita_a_respuesta(cita)


@router.get(
    "/negocios/{negocio_id}/citas",
    response_model=CitasNegocioListaRespuesta,
    summary="Listar citas del negocio",
    description="Lista todas las citas de un negocio (solo dueño)"
)
async def listar_citas_negocio(
    negocio_id: UUID,
    estado: Optional[str] = Query(None, description="Filtrar por estado"),
    fecha_inicio: Optional[str] = Query(None, description="Fecha inicio (YYYY-MM-DD)"),
    fecha_fin: Optional[str] = Query(None, description="Fecha fin (YYYY-MM-DD)"),
    pagina: int = Query(1, ge=1, description="Número de página"),
    por_pagina: int = Query(50, ge=1, le=100, description="Elementos por página"),
    db: AsyncSession = Depends(obtener_db),
    usuario: UsuarioEnToken = Depends(obtener_usuario_actual)
):
    """
    Lista todas las citas de un negocio.

    Solo el dueño del negocio puede acceder a este endpoint.
    Permite filtrar por estado y rango de fechas.
    """
    service = CitaService(db)

    # Verificar que es dueño
    es_dueno = await service.verificar_es_dueno(negocio_id, usuario.id)
    if not es_dueno:
        raise ErrorProhibido("Solo el dueño del negocio puede ver todas las citas")

    citas, total = await service.listar_citas_negocio(
        negocio_id=negocio_id,
        fecha_inicio=fecha_inicio,
        fecha_fin=fecha_fin,
        estado=estado,
        pagina=pagina,
        por_pagina=por_pagina
    )

    return CitasNegocioListaRespuesta(
        citas=[service._cita_a_respuesta(c) for c in citas],
        total=total,
        pagina=pagina,
        por_pagina=por_pagina
    )


# ==========================================================
# Endpoints cross-negocio (mis citas)
# ==========================================================

@router.get(
    "/citas/me",
    response_model=CitasListaRespuesta,
    summary="Mis citas",
    description="Lista todas las citas del usuario actual"
)
async def mis_citas(
    estado: Optional[str] = Query(None, description="Filtrar por estado"),
    pagina: int = Query(1, ge=1, description="Número de página"),
    por_pagina: int = Query(20, ge=1, le=100, description="Elementos por página"),
    db: AsyncSession = Depends(obtener_db),
    usuario: UsuarioEnToken = Depends(obtener_usuario_actual)
):
    """
    Lista todas las citas del usuario actual en todos los negocios.

    Permite filtrar por estado de la cita.
    Ordenadas por fecha de inicio descendente (más recientes primero).
    """
    service = CitaService(db)
    citas, total = await service.listar_citas_usuario(
        usuario_id=usuario.id,
        estado=estado,
        pagina=pagina,
        por_pagina=por_pagina
    )

    return CitasListaRespuesta(
        citas=[service._cita_a_respuesta(c) for c in citas],
        total=total,
        pagina=pagina,
        por_pagina=por_pagina
    )


# ==========================================================
# Endpoints de no-show y feedback
# ==========================================================

@router.patch(
    "/negocios/{negocio_id}/citas/{cita_id}/no-show",
    response_model=CitaRespuesta,
    summary="Marcar cita como no asistió",
    description="El dueño del negocio marca una cita pasada como 'no_show'"
)
async def marcar_no_show(
    negocio_id: UUID,
    cita_id: UUID,
    db: AsyncSession = Depends(obtener_db),
    usuario: UsuarioEnToken = Depends(obtener_usuario_actual)
):
    """
    Marca una cita como 'no_show' (el cliente no se presentó).

    Solo el dueño del negocio puede realizar esta acción.
    La cita debe estar en estado 'confirmada' o 'completada'
    y su fecha_hora_fin debe ser anterior al momento actual.
    """
    service = CitaService(db)
    cita = await service.marcar_no_show(
        cita_id=cita_id,
        negocio_id=negocio_id,
        usuario_id=usuario.id
    )
    return service._cita_a_respuesta(cita)


@router.post(
    "/citas/{cita_id}/feedback",
    response_model=FeedbackRespuesta,
    status_code=status.HTTP_201_CREATED,
    summary="Crear feedback de cita",
    description="El cliente deja feedback sobre su experiencia en la cita"
)
async def crear_feedback(
    cita_id: UUID,
    datos: FeedbackCrear,
    db: AsyncSession = Depends(obtener_db),
    usuario: UsuarioEnToken = Depends(obtener_usuario_actual)
):
    """
    Crea el feedback de una cita completada.

    Solo el cliente dueño de la cita puede dejar feedback.
    La cita debe haber terminado y no debe estar cancelada ni no_show.
    Solo se permite un feedback por cita.
    """
    service = FeedbackService(db)
    return await service.crear_feedback(
        cita_id=cita_id,
        usuario_id=usuario.id,
        datos=datos
    )


@router.get(
    "/citas/{cita_id}/feedback",
    response_model=FeedbackRespuesta,
    summary="Obtener feedback de cita",
    description="Obtiene el feedback de una cita si existe"
)
async def obtener_feedback(
    cita_id: UUID,
    db: AsyncSession = Depends(obtener_db),
    usuario: UsuarioEnToken = Depends(obtener_usuario_actual)
):
    """
    Obtiene el feedback de una cita.

    Retorna 404 si la cita no tiene feedback registrado.
    """
    service = FeedbackService(db)
    feedback = await service.obtener_feedback_cita(cita_id=cita_id)
    if not feedback:
        raise ErrorNoEncontrado("Esta cita no tiene feedback")
    return feedback
