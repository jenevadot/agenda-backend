"""
Schemas Pydantic para preferencias de usuario.
"""
from datetime import datetime
from typing import List, Optional
from uuid import UUID

from pydantic import BaseModel, Field, field_validator

DIAS_VALIDOS = {"lunes", "martes", "miercoles", "jueves", "viernes", "sabado", "domingo"}


class PreferenciasCrear(BaseModel):
    """Schema para crear o reemplazar preferencias de usuario."""

    dias_preferentes: List[str] = Field(
        default_factory=list,
        description="Días de la semana preferidos"
    )
    negocio_id: Optional[UUID] = Field(
        default=None,
        description="ID del negocio preferido"
    )
    personal_id: Optional[UUID] = Field(
        default=None,
        description="ID del profesional preferido"
    )
    comentario: Optional[str] = Field(
        default=None,
        max_length=500,
        description="Comentario adicional sobre preferencias"
    )

    @field_validator("dias_preferentes")
    @classmethod
    def validar_dias(cls, v: List[str]) -> List[str]:
        """Valida que los días sean valores válidos."""
        for dia in v:
            if dia not in DIAS_VALIDOS:
                raise ValueError(
                    f"Día inválido: '{dia}'. Valores permitidos: {', '.join(sorted(DIAS_VALIDOS))}"
                )
        return v

    model_config = {
        "json_schema_extra": {
            "example": {
                "dias_preferentes": ["lunes", "miercoles", "viernes"],
                "negocio_id": "550e8400-e29b-41d4-a716-446655440000",
                "personal_id": None,
                "comentario": "Prefiero citas por la mañana"
            }
        }
    }


class PreferenciasRespuesta(BaseModel):
    """Schema para respuesta con datos de preferencias."""

    id: UUID
    usuario_id: UUID
    dias_preferentes: List[str]
    negocio_id: Optional[UUID]
    personal_id: Optional[UUID]
    comentario: Optional[str]
    creado_en: datetime
    actualizado_en: datetime

    model_config = {
        "from_attributes": True,
        "json_schema_extra": {
            "example": {
                "id": "660e8400-e29b-41d4-a716-446655440001",
                "usuario_id": "550e8400-e29b-41d4-a716-446655440000",
                "dias_preferentes": ["lunes", "viernes"],
                "negocio_id": None,
                "personal_id": None,
                "comentario": None,
                "creado_en": "2026-02-25T10:00:00-05:00",
                "actualizado_en": "2026-02-25T10:00:00-05:00"
            }
        }
    }
