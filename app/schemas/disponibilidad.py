"""
Schemas Pydantic para disponibilidad.
Define las estructuras de datos para consulta y respuesta de disponibilidad.
"""
from datetime import date, time, timedelta
from typing import Dict, List, Optional
from uuid import UUID

from pydantic import BaseModel, Field, field_validator

from app.utils.tiempo import ahora_lima


class PersonalSimple(BaseModel):
    """Información básica del personal disponible."""
    id: UUID = Field(..., description="ID del personal")
    nombre: str = Field(..., description="Nombre del personal")


class SlotDisponible(BaseModel):
    """Representa un slot de tiempo disponible para reservar."""
    hora_inicio: time = Field(..., description="Hora de inicio del slot")
    hora_fin: time = Field(..., description="Hora de fin del slot")
    personal_disponible: List[PersonalSimple] = Field(
        ..., description="Lista de personal disponible para este slot"
    )


class SlotsPorPeriodo(BaseModel):
    """Slots agrupados por período del día."""
    manana: List[SlotDisponible] = Field(default=[], description="Slots de 06:00 a 11:59")
    mediodia: List[SlotDisponible] = Field(default=[], description="Slots de 12:00 a 15:59")
    tarde: List[SlotDisponible] = Field(default=[], description="Slots de 16:00 a 20:00")


class DisponibilidadPorFecha(BaseModel):
    """Disponibilidad para una fecha específica."""
    fecha: date = Field(..., description="Fecha")
    dia_semana: str = Field(..., description="Nombre del día de la semana")
    slots: List[SlotDisponible] = Field(..., description="Slots disponibles")
    slots_por_periodo: Optional[SlotsPorPeriodo] = Field(
        None, description="Slots agrupados por período (si se solicita)"
    )


class DisponibilidadRespuesta(BaseModel):
    """Respuesta de consulta de disponibilidad."""
    servicio_id: UUID = Field(..., description="ID del servicio consultado")
    servicio_nombre: str = Field(..., description="Nombre del servicio")
    duracion_minutos: int = Field(..., description="Duración del servicio en minutos")
    fecha_inicio: date = Field(..., description="Fecha de inicio del rango consultado")
    fecha_fin: date = Field(..., description="Fecha de fin del rango consultado")
    disponibilidad: List[DisponibilidadPorFecha] = Field(
        ..., description="Disponibilidad por fecha"
    )


class DisponibilidadConsulta(BaseModel):
    """Parámetros de consulta de disponibilidad."""
    servicio_id: UUID = Field(..., description="ID del servicio a consultar")
    fecha_inicio: date = Field(..., description="Fecha de inicio del rango")
    fecha_fin: date = Field(..., description="Fecha de fin del rango")
    personal_id: Optional[UUID] = Field(None, description="ID del personal específico")
    agrupar_por_periodo: bool = Field(False, description="Agrupar slots por período del día")

    @field_validator('fecha_inicio')
    @classmethod
    def validar_fecha_inicio(cls, v):
        """Valida que la fecha de inicio no sea en el pasado."""
        hoy = ahora_lima().date()
        if v < hoy:
            raise ValueError('fecha_inicio no puede ser en el pasado')
        return v

    @field_validator('fecha_fin')
    @classmethod
    def validar_fecha_fin(cls, v, info):
        """Valida que fecha_fin sea posterior a fecha_inicio y dentro de 2 meses."""
        fecha_inicio = info.data.get('fecha_inicio')
        if fecha_inicio and v < fecha_inicio:
            raise ValueError('fecha_fin debe ser posterior a fecha_inicio')

        # Máximo 2 meses
        if fecha_inicio:
            max_fecha = fecha_inicio + timedelta(days=62)
            if v > max_fecha:
                raise ValueError('El rango máximo es de 2 meses')
        return v
