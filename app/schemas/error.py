"""
Schemas para respuestas de error.
"""
from datetime import datetime
from typing import Any, Dict

from pydantic import BaseModel, Field


class ErrorRespuesta(BaseModel):
    """
    Schema estandar para respuestas de error de la API.
    Todas las respuestas de error siguen este formato.
    """

    error: str = Field(
        ...,
        description="Codigo de error en mayusculas (ej: SLOT_NO_DISPONIBLE)",
        examples=["ERROR_VALIDACION", "NO_ENCONTRADO"]
    )
    mensaje: str = Field(
        ...,
        description="Mensaje legible para el usuario",
        examples=["El horario seleccionado ya no esta disponible"]
    )
    detalles: Dict[str, Any] = Field(
        default_factory=dict,
        description="Informacion adicional sobre el error",
        examples=[{"campo": "email", "razon": "formato invalido"}]
    )
    timestamp: datetime = Field(
        ...,
        description="Fecha y hora del error en formato ISO 8601",
        examples=["2026-02-06T10:30:00-05:00"]
    )

    model_config = {
        "json_schema_extra": {
            "example": {
                "error": "ERROR_VALIDACION",
                "mensaje": "El email proporcionado no es valido",
                "detalles": {"campo": "email"},
                "timestamp": "2026-02-06T10:30:00-05:00"
            }
        }
    }
