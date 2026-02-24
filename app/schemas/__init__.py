"""
Schemas Pydantic para validacion y serializacion
"""
from app.schemas.error import ErrorRespuesta
from app.schemas.auth import (
    UsuarioRegistrar,
    UsuarioLogin,
    TokenRespuesta,
    UsuarioEnToken,
    UsuarioRespuesta,
)
from app.schemas.disponibilidad import (
    SlotDisponible,
    SlotsPorPeriodo,
    DisponibilidadPorFecha,
    DisponibilidadRespuesta,
    DisponibilidadConsulta,
)
from app.schemas.cita import (
    InfoCliente,
    CitaCrear,
    CitaEditar,
    CitaRespuesta,
    CitaListaItem,
    CitasListaRespuesta,
)

__all__ = [
    # Error
    "ErrorRespuesta",
    # Auth
    "UsuarioRegistrar",
    "UsuarioLogin",
    "TokenRespuesta",
    "UsuarioEnToken",
    "UsuarioRespuesta",
    # Disponibilidad
    "SlotDisponible",
    "SlotsPorPeriodo",
    "DisponibilidadPorFecha",
    "DisponibilidadRespuesta",
    "DisponibilidadConsulta",
    # Citas
    "InfoCliente",
    "CitaCrear",
    "CitaEditar",
    "CitaRespuesta",
    "CitaListaItem",
    "CitasListaRespuesta",
]
