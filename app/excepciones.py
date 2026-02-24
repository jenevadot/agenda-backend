"""
Excepciones personalizadas de la aplicacion.
Jerarquia de errores mapeada a codigos HTTP apropiados.
"""
from typing import Any, Dict, Optional


class ExcepcionApp(Exception):
    """
    Excepcion base de la aplicacion.
    Todas las excepciones personalizadas heredan de esta clase.
    """

    def __init__(
        self,
        codigo_error: str,
        mensaje: str,
        codigo_http: int = 500,
        detalles: Optional[Dict[str, Any]] = None
    ):
        """
        Args:
            codigo_error: Codigo identificador del error (ej: SLOT_NO_DISPONIBLE)
            mensaje: Mensaje legible para el usuario
            codigo_http: Codigo HTTP de respuesta
            detalles: Informacion adicional sobre el error
        """
        self.codigo_error = codigo_error
        self.mensaje = mensaje
        self.codigo_http = codigo_http
        self.detalles = detalles or {}
        super().__init__(mensaje)


class ErrorValidacion(ExcepcionApp):
    """Error de validacion de datos de entrada (HTTP 422)"""

    def __init__(
        self,
        mensaje: str,
        detalles: Optional[Dict[str, Any]] = None
    ):
        super().__init__(
            codigo_error="ERROR_VALIDACION",
            mensaje=mensaje,
            codigo_http=422,
            detalles=detalles
        )


class ErrorConflicto(ExcepcionApp):
    """Error de conflicto - recurso en conflicto (HTTP 409)"""

    def __init__(
        self,
        mensaje: str,
        detalles: Optional[Dict[str, Any]] = None
    ):
        super().__init__(
            codigo_error="CONFLICTO",
            mensaje=mensaje,
            codigo_http=409,
            detalles=detalles
        )


class ErrorNoEncontrado(ExcepcionApp):
    """Error cuando un recurso no existe (HTTP 404)"""

    def __init__(
        self,
        mensaje: str,
        detalles: Optional[Dict[str, Any]] = None
    ):
        super().__init__(
            codigo_error="NO_ENCONTRADO",
            mensaje=mensaje,
            codigo_http=404,
            detalles=detalles
        )


class ErrorNoAutorizado(ExcepcionApp):
    """Error de autenticacion - token invalido o ausente (HTTP 401)"""

    def __init__(
        self,
        mensaje: str = "No autorizado",
        detalles: Optional[Dict[str, Any]] = None
    ):
        super().__init__(
            codigo_error="NO_AUTORIZADO",
            mensaje=mensaje,
            codigo_http=401,
            detalles=detalles
        )


class ErrorProhibido(ExcepcionApp):
    """Error de autorizacion - permisos insuficientes (HTTP 403)"""

    def __init__(
        self,
        mensaje: str = "Acceso prohibido",
        detalles: Optional[Dict[str, Any]] = None
    ):
        super().__init__(
            codigo_error="PROHIBIDO",
            mensaje=mensaje,
            codigo_http=403,
            detalles=detalles
        )


class ErrorSlotNoDisponible(ExcepcionApp):
    """Error cuando un slot de cita ya no esta disponible (HTTP 409)"""

    def __init__(
        self,
        mensaje: str = "El horario seleccionado ya no esta disponible",
        detalles: Optional[Dict[str, Any]] = None
    ):
        super().__init__(
            codigo_error="SLOT_NO_DISPONIBLE",
            mensaje=mensaje,
            codigo_http=409,
            detalles=detalles
        )


class ErrorBaseDatos(ExcepcionApp):
    """Error de base de datos (HTTP 503)"""

    def __init__(
        self,
        mensaje: str = "Error de base de datos",
        detalles: Optional[Dict[str, Any]] = None
    ):
        super().__init__(
            codigo_error="ERROR_BASE_DATOS",
            mensaje=mensaje,
            codigo_http=503,
            detalles=detalles
        )
