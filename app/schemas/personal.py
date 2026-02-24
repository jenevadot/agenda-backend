"""
Schemas Pydantic para la gestión de personal (empleados).
"""
from datetime import datetime
from typing import List, Optional
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field


class ServicioResumen(BaseModel):
    """Resumen de servicio para incluir en respuestas de personal."""
    id: UUID
    nombre: str
    duracion_minutos: int

    model_config = {"from_attributes": True}


class PersonalCrear(BaseModel):
    """Schema para crear un nuevo miembro del personal."""
    nombre: str = Field(
        ...,
        min_length=2,
        max_length=255,
        description="Nombre del personal"
    )
    email: EmailStr = Field(
        ...,
        description="Email del personal"
    )


class PersonalActualizar(BaseModel):
    """Schema para actualizar un miembro del personal."""
    nombre: Optional[str] = Field(
        None,
        min_length=2,
        max_length=255,
        description="Nombre del personal"
    )
    email: Optional[EmailStr] = Field(
        None,
        description="Email del personal"
    )
    activo: Optional[bool] = Field(
        None,
        description="Estado activo del personal"
    )


class PersonalRespuesta(BaseModel):
    """Schema de respuesta para un miembro del personal."""
    id: UUID
    nombre: str
    email: str
    activo: bool
    servicios: List[ServicioResumen] = []
    creado_en: datetime

    model_config = {"from_attributes": True}


class PersonalListado(BaseModel):
    """Schema de respuesta para listado de personal."""
    items: List[PersonalRespuesta]
    total: int
