"""
Schemas Pydantic para la gestión de servicios.
"""
from datetime import datetime
from decimal import Decimal
from typing import List, Optional
from uuid import UUID

from pydantic import BaseModel, Field, field_validator


class PersonalResumen(BaseModel):
    """Resumen de personal para incluir en respuestas de servicio."""
    id: UUID
    nombre: str

    model_config = {"from_attributes": True}


class ServicioCrear(BaseModel):
    """Schema para crear un nuevo servicio."""
    nombre: str = Field(
        ...,
        min_length=2,
        max_length=255,
        description="Nombre del servicio"
    )
    duracion_minutos: int = Field(
        ...,
        ge=15,
        le=480,
        description="Duración del servicio en minutos (15-480)"
    )
    precio_pen: Decimal = Field(
        ...,
        gt=0,
        description="Precio en soles peruanos"
    )
    personal_ids: Optional[List[UUID]] = Field(
        default=[],
        description="IDs del personal calificado para este servicio"
    )

    @field_validator('precio_pen')
    @classmethod
    def validar_precio(cls, v: Decimal) -> Decimal:
        """Valida y redondea el precio a 2 decimales."""
        if v <= 0:
            raise ValueError('El precio debe ser mayor a 0')
        return round(v, 2)


class ServicioActualizar(BaseModel):
    """Schema para actualizar un servicio existente."""
    nombre: Optional[str] = Field(
        None,
        min_length=2,
        max_length=255,
        description="Nombre del servicio"
    )
    duracion_minutos: Optional[int] = Field(
        None,
        ge=15,
        le=480,
        description="Duración del servicio en minutos (15-480)"
    )
    precio_pen: Optional[Decimal] = Field(
        None,
        gt=0,
        description="Precio en soles peruanos"
    )
    personal_ids: Optional[List[UUID]] = Field(
        None,
        description="IDs del personal calificado para este servicio"
    )
    activo: Optional[bool] = Field(
        None,
        description="Estado activo del servicio"
    )

    @field_validator('precio_pen')
    @classmethod
    def validar_precio(cls, v: Optional[Decimal]) -> Optional[Decimal]:
        """Valida y redondea el precio a 2 decimales."""
        if v is not None:
            if v <= 0:
                raise ValueError('El precio debe ser mayor a 0')
            return round(v, 2)
        return v


class ServicioRespuesta(BaseModel):
    """Schema de respuesta para un servicio."""
    id: UUID
    negocio_id: UUID
    nombre: str
    duracion_minutos: int
    precio_pen: Decimal
    activo: bool
    personal: List[PersonalResumen] = []
    creado_en: datetime

    model_config = {"from_attributes": True}


class ServiciosListado(BaseModel):
    """Schema de respuesta para listado paginado de servicios."""
    items: List[ServicioRespuesta]
    total: int
    pagina: int
    por_pagina: int
