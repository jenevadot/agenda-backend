"""
Schemas Pydantic para la configuración de negocio (horarios y excepciones).
"""
from datetime import date, datetime, time
from typing import List
from uuid import UUID

from pydantic import BaseModel, Field, field_validator, model_validator

from app.models.horario_negocio import DIAS_SEMANA


class HorarioCrear(BaseModel):
    """Schema para crear un horario de negocio."""
    dia_semana: int = Field(
        ...,
        ge=0,
        le=6,
        description="Día de la semana (0=Lunes, 6=Domingo)"
    )
    hora_apertura: time = Field(
        ...,
        description="Hora de apertura"
    )
    hora_cierre: time = Field(
        ...,
        description="Hora de cierre"
    )

    @model_validator(mode='after')
    def validar_horas(self):
        """Valida que la hora de apertura sea anterior a la de cierre."""
        if self.hora_apertura >= self.hora_cierre:
            raise ValueError('La hora de apertura debe ser anterior a la hora de cierre')
        return self


class HorarioRespuesta(BaseModel):
    """Schema de respuesta para un horario de negocio."""
    id: UUID
    dia_semana: int
    dia_nombre: str
    hora_apertura: time
    hora_cierre: time
    activo: bool

    model_config = {"from_attributes": True}

    @classmethod
    def from_orm_with_day_name(cls, horario) -> "HorarioRespuesta":
        """Crea una instancia incluyendo el nombre del día."""
        return cls(
            id=horario.id,
            dia_semana=horario.dia_semana,
            dia_nombre=DIAS_SEMANA.get(horario.dia_semana, "Desconocido"),
            hora_apertura=horario.hora_apertura,
            hora_cierre=horario.hora_cierre,
            activo=horario.activo
        )


class HorariosConfigurar(BaseModel):
    """Schema para configurar todos los horarios de un negocio."""
    horarios: List[HorarioCrear] = Field(
        ...,
        description="Lista de horarios a configurar"
    )

    @field_validator('horarios')
    @classmethod
    def validar_dias_unicos(cls, v: List[HorarioCrear]) -> List[HorarioCrear]:
        """Valida que no haya días duplicados."""
        dias = [h.dia_semana for h in v]
        if len(dias) != len(set(dias)):
            raise ValueError('No puede haber días duplicados en la configuración')
        return v


class FechaExcepcionCrear(BaseModel):
    """Schema para crear una fecha de excepción."""
    fecha_excepcion: date = Field(
        ...,
        description="Fecha de excepción (día no laborable)"
    )
    motivo: str = Field(
        ...,
        min_length=2,
        max_length=255,
        description="Motivo o razón del cierre"
    )

    @field_validator('fecha_excepcion')
    @classmethod
    def validar_fecha_futura(cls, v: date) -> date:
        """Valida que la fecha sea hoy o una fecha futura."""
        from app.utils.tiempo import ahora_lima
        if v < ahora_lima().date():
            raise ValueError('La fecha debe ser hoy o una fecha futura')
        return v


class FechaExcepcionRespuesta(BaseModel):
    """Schema de respuesta para una fecha de excepción."""
    id: UUID
    fecha_excepcion: date
    motivo: str
    creado_en: datetime

    model_config = {"from_attributes": True}
