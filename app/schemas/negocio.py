"""
Schemas Pydantic para la gestión de negocios.
"""
from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field


class NegocioCrear(BaseModel):
    """Schema para crear un nuevo negocio."""
    nombre: str = Field(
        ...,
        min_length=2,
        max_length=255,
        description="Nombre del negocio"
    )
    direccion: Optional[str] = Field(
        None,
        max_length=500,
        description="Dirección del negocio"
    )
    telefono: Optional[str] = Field(
        None,
        pattern=r'^\d{7,15}$',
        description="Teléfono de contacto (7-15 dígitos)"
    )


class NegocioActualizar(BaseModel):
    """Schema para actualizar un negocio existente."""
    nombre: Optional[str] = Field(
        None,
        min_length=2,
        max_length=255,
        description="Nombre del negocio"
    )
    direccion: Optional[str] = Field(
        None,
        max_length=500,
        description="Dirección del negocio"
    )
    telefono: Optional[str] = Field(
        None,
        pattern=r'^\d{7,15}$',
        description="Teléfono de contacto (7-15 dígitos)"
    )
    activo: Optional[bool] = Field(
        None,
        description="Estado activo del negocio"
    )


class NegocioRespuesta(BaseModel):
    """Schema de respuesta para un negocio."""
    id: UUID
    nombre: str
    slug: str
    direccion: Optional[str]
    telefono: Optional[str]
    activo: bool
    creado_en: datetime

    model_config = {"from_attributes": True}


class NegocioConDueno(NegocioRespuesta):
    """Schema de respuesta que incluye información del dueño."""
    dueno_id: UUID

    model_config = {"from_attributes": True}


class NegocioPublicoRespuesta(BaseModel):
    """
    Schema de respuesta pública de negocio (sin información sensible).
    Usado para directorio público de negocios.
    """
    id: UUID
    nombre: str
    slug: str
    direccion: Optional[str] = None
    telefono: Optional[str] = None
    activo: bool

    model_config = {"from_attributes": True}
