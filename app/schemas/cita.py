"""
Schemas Pydantic para citas.
Define las estructuras de datos para crear, modificar y consultar citas.
"""
from datetime import datetime
from enum import Enum
from typing import Optional, List
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field, field_validator
import re


class InfoCliente(BaseModel):
    """Información de contacto del cliente."""
    nombre: str = Field(..., min_length=2, max_length=255, description="Nombre del cliente")
    email: EmailStr = Field(..., description="Email del cliente")
    telefono: str = Field(..., description="Teléfono del cliente (9 dígitos peruano)")

    @field_validator('telefono')
    @classmethod
    def validar_telefono_peruano(cls, v):
        """Valida formato de teléfono peruano (9 dígitos comenzando con 9)."""
        patron = r'^9\d{8}$'
        if not re.match(patron, v):
            raise ValueError('El teléfono debe ser un número peruano de 9 dígitos que empiece con 9')
        return v


class CitaCrear(BaseModel):
    """Datos para crear una nueva cita."""
    servicio_id: UUID = Field(..., description="ID del servicio a reservar")
    personal_id: Optional[UUID] = Field(None, description="ID del personal específico (opcional)")
    fecha_hora_cita: datetime = Field(..., description="Fecha y hora de inicio de la cita")
    cliente_nombre: str = Field(..., min_length=2, max_length=255, description="Nombre del cliente")
    cliente_email: EmailStr = Field(..., description="Email del cliente")
    cliente_telefono: str = Field(..., description="Teléfono del cliente")

    @field_validator('cliente_telefono')
    @classmethod
    def validar_telefono(cls, v):
        """Valida formato de teléfono peruano."""
        patron = r'^9\d{8}$'
        if not re.match(patron, v):
            raise ValueError('El teléfono debe ser un número peruano de 9 dígitos que empiece con 9')
        return v


class CitaEditar(BaseModel):
    """Datos para editar una cita existente."""
    personal_id: Optional[UUID] = Field(None, description="Nuevo personal asignado")
    fecha_hora_cita: Optional[datetime] = Field(None, description="Nueva fecha y hora")


class CitaConfirmarEdicion(BaseModel):
    """Datos para confirmar la edición de una cita."""
    fecha_hora_cita: datetime = Field(..., description="Nueva fecha y hora confirmada")
    personal_id: Optional[UUID] = Field(None, description="Nuevo personal asignado (opcional)")


class PersonalEnCita(BaseModel):
    """Información del personal en la respuesta de cita."""
    id: UUID
    nombre: str

    class Config:
        from_attributes = True


class ServicioEnCita(BaseModel):
    """Información del servicio en la respuesta de cita."""
    id: UUID
    nombre: str
    duracion_minutos: int

    class Config:
        from_attributes = True


class NegocioEnCita(BaseModel):
    """Información del negocio en la respuesta de cita."""
    id: UUID
    nombre: str
    slug: str

    class Config:
        from_attributes = True


class CitaRespuesta(BaseModel):
    """Respuesta con información completa de una cita."""
    id: UUID = Field(..., description="ID de la cita")
    numero_confirmacion: str = Field(..., description="Código de confirmación")
    estado: str = Field(..., description="Estado de la cita")

    # Información del cliente
    cliente_nombre: str
    cliente_email: str
    cliente_telefono: str

    # Horario
    fecha_hora_inicio: datetime = Field(..., description="Fecha y hora de inicio")
    fecha_hora_fin: datetime = Field(..., description="Fecha y hora de fin")

    # Relaciones
    negocio: NegocioEnCita
    servicio: ServicioEnCita
    personal: PersonalEnCita

    # Feedback
    tiene_feedback: bool = Field(default=False, description="Si la cita ya tiene feedback")

    # Timestamps
    creado_en: datetime
    actualizado_en: datetime

    class Config:
        from_attributes = True


class CitaListaItem(BaseModel):
    """Elemento de lista de citas (versión resumida)."""
    id: UUID
    numero_confirmacion: str
    estado: str
    fecha_hora_inicio: datetime
    fecha_hora_fin: datetime
    servicio_nombre: str
    personal_nombre: str
    negocio_nombre: str

    class Config:
        from_attributes = True


class CitasListaRespuesta(BaseModel):
    """Respuesta de lista de citas con paginación."""
    citas: List[CitaRespuesta]
    total: int
    pagina: int
    por_pagina: int


class CitasNegocioListaRespuesta(BaseModel):
    """Respuesta de lista de citas del negocio con paginación."""
    citas: List[CitaRespuesta]
    total: int
    pagina: int
    por_pagina: int


# ==========================================================
# Schemas de feedback de cita
# ==========================================================

class SatisfaccionCita(str, Enum):
    """Nivel de satisfacción general."""
    SATISFECHO = "satisfecho"
    NORMAL = "normal"
    NO_SATISFECHO = "no_satisfecho"


class MotivoCita(str, Enum):
    """Motivos de la opinión del cliente."""
    TECNICA = "tecnica"
    HIGIENE = "higiene"
    DURACION = "duracion"
    PUNTUALIDAD = "puntualidad"
    COMUNICACION = "comunicacion"


class FeedbackCrear(BaseModel):
    """Datos para crear feedback de una cita."""
    satisfaccion: SatisfaccionCita = Field(..., description="Satisfacción general del servicio")
    motivos: List[MotivoCita] = Field(default=[], description="Motivos de la opinión")
    recomienda: bool = Field(..., description="Si recomendaría la barbería")
    comentario: Optional[str] = Field(None, max_length=500, description="Comentario libre")


class FeedbackRespuesta(BaseModel):
    """Respuesta con el feedback de una cita."""
    id: UUID
    cita_id: UUID
    satisfaccion: str
    motivos: List[str]
    recomienda: bool
    comentario: Optional[str]
    creado_en: datetime

    class Config:
        from_attributes = True
