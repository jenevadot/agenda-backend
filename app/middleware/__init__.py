"""
Middleware de la aplicacion
"""
from app.middleware.manejador_errores import registrar_manejadores_excepciones
from app.middleware.auth import (
    obtener_usuario_actual,
    requerir_rol,
    requerir_cliente,
    requerir_dueno,
)

__all__ = [
    "registrar_manejadores_excepciones",
    "obtener_usuario_actual",
    "requerir_rol",
    "requerir_cliente",
    "requerir_dueno",
]
