"""
Schemas Pydantic para actualización de perfil de usuario.
"""
from typing import Optional

from pydantic import BaseModel, Field


class PerfilActualizar(BaseModel):
    """Schema para actualizar datos del perfil del usuario autenticado."""

    nombre_completo: Optional[str] = Field(
        default=None,
        min_length=2,
        max_length=255,
        description="Nombre completo del usuario"
    )
    telefono: Optional[str] = Field(
        default=None,
        pattern=r'^9\d{8}$',
        description="Teléfono peruano (9 dígitos comenzando con 9)"
    )

    model_config = {
        "json_schema_extra": {
            "example": {
                "nombre_completo": "Juan Pérez García",
                "telefono": "987654321"
            }
        }
    }
