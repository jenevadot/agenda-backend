"""
Router de disponibilidad.
Endpoint para consultar slots de tiempo disponibles.
"""
from datetime import date, timedelta
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import obtener_db
from app.services.disponibilidad_service import DisponibilidadService, SlotInfo
from app.schemas.disponibilidad import (
    DisponibilidadRespuesta,
    DisponibilidadPorFecha,
    SlotDisponible,
    SlotsPorPeriodo
)
from app.models.horario_negocio import DIAS_SEMANA
from app.utils.tiempo import ahora_lima

router = APIRouter(tags=["Disponibilidad"])


def agrupar_slots_por_periodo(slots: list[SlotDisponible]) -> SlotsPorPeriodo:
    """
    Agrupa los slots por período del día.

    Períodos:
    - mañana: 06:00 - 11:59
    - mediodía: 12:00 - 15:59
    - tarde: 16:00 - 20:00
    """
    resultado = SlotsPorPeriodo()

    for slot in slots:
        hora = slot.hora_inicio.hour
        if 6 <= hora < 12:
            resultado.manana.append(slot)
        elif 12 <= hora < 16:
            resultado.mediodia.append(slot)
        elif 16 <= hora <= 20:
            resultado.tarde.append(slot)

    return resultado


def convertir_slot_info(slot_info: SlotInfo) -> SlotDisponible:
    """Convierte SlotInfo interno a SlotDisponible (schema Pydantic)."""
    from app.schemas.disponibilidad import PersonalSimple

    personal_lista = [
        PersonalSimple(id=pid, nombre=pnombre)
        for pid, pnombre in slot_info.personal_disponible
    ]

    return SlotDisponible(
        hora_inicio=slot_info.hora_inicio,
        hora_fin=slot_info.hora_fin,
        personal_disponible=personal_lista
    )


@router.get(
    "/negocios/{negocio_id}/disponibilidad",
    response_model=DisponibilidadRespuesta,
    summary="Consultar disponibilidad",
    description="Obtiene los slots de tiempo disponibles para reservar un servicio"
)
async def consultar_disponibilidad(
    negocio_id: UUID,
    servicio_id: UUID = Query(..., description="ID del servicio a consultar"),
    fecha_inicio: date = Query(..., description="Fecha de inicio del rango"),
    fecha_fin: date = Query(..., description="Fecha de fin del rango"),
    personal_id: Optional[UUID] = Query(None, description="ID del personal específico"),
    agrupar_por_periodo: bool = Query(False, description="Agrupar slots por período del día"),
    db: AsyncSession = Depends(obtener_db)
) -> DisponibilidadRespuesta:
    """
    Consulta la disponibilidad de slots para un servicio.

    - Si no se especifica `personal_id`, retorna slots donde al menos un
      miembro del personal calificado está disponible.
    - Si se especifica `personal_id`, retorna solo slots de ese personal.
    - El rango máximo es de 2 meses.
    - Los slots se generan cada 30 minutos.

    **Nota:** Los slots en el pasado no se muestran.
    """
    # Validaciones
    hoy = ahora_lima().date()
    if fecha_inicio < hoy:
        fecha_inicio = hoy

    if fecha_fin < fecha_inicio:
        raise HTTPException(
            status_code=400,
            detail="fecha_fin debe ser posterior a fecha_inicio"
        )

    # Máximo 2 meses
    max_fecha = fecha_inicio + timedelta(days=62)
    if fecha_fin > max_fecha:
        fecha_fin = max_fecha

    # Calcular disponibilidad
    service = DisponibilidadService(db)
    resultado = await service.calcular_disponibilidad(
        negocio_id=negocio_id,
        servicio_id=servicio_id,
        fecha_inicio=fecha_inicio,
        fecha_fin=fecha_fin,
        personal_id=personal_id
    )

    # Formatear respuesta
    disponibilidad: list[DisponibilidadPorFecha] = []
    for fecha, slots_info in sorted(resultado.slots_por_fecha.items()):
        # Convertir SlotInfo a SlotDisponible
        slots = [convertir_slot_info(s) for s in slots_info]

        item = DisponibilidadPorFecha(
            fecha=fecha,
            dia_semana=DIAS_SEMANA.get(fecha.weekday(), "Desconocido"),
            slots=slots
        )

        if agrupar_por_periodo:
            item.slots_por_periodo = agrupar_slots_por_periodo(slots)

        disponibilidad.append(item)

    return DisponibilidadRespuesta(
        servicio_id=servicio_id,
        servicio_nombre=resultado.servicio_nombre,
        duracion_minutos=resultado.duracion_minutos,
        fecha_inicio=fecha_inicio,
        fecha_fin=fecha_fin,
        disponibilidad=disponibilidad
    )
