"""
Middleware para manejo global de excepciones.
Convierte todas las excepciones en respuestas JSON consistentes.
"""
import logging
from typing import Callable

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError, OperationalError

from app.excepciones import ExcepcionApp
from app.utils.tiempo import ahora_lima

logger = logging.getLogger(__name__)


def registrar_manejadores_excepciones(app: FastAPI) -> None:
    """
    Registra los manejadores de excepciones en la aplicacion FastAPI.

    Args:
        app: Instancia de la aplicacion FastAPI
    """

    @app.exception_handler(ExcepcionApp)
    async def manejar_excepcion_app(
        request: Request,
        exc: ExcepcionApp
    ) -> JSONResponse:
        """
        Maneja excepciones personalizadas de la aplicacion.
        Retorna respuesta JSON con el formato estandar de error.
        """
        return JSONResponse(
            status_code=exc.codigo_http,
            content={
                "error": exc.codigo_error,
                "mensaje": exc.mensaje,
                "detalles": exc.detalles,
                "timestamp": ahora_lima().isoformat()
            }
        )

    @app.exception_handler(IntegrityError)
    async def manejar_error_integridad(
        request: Request,
        exc: IntegrityError
    ) -> JSONResponse:
        """
        Maneja errores de integridad de base de datos.
        Tipicamente ocurren por violaciones de unicidad o foreign keys.
        """
        logger.warning(f"Error de integridad: {exc}")
        return JSONResponse(
            status_code=409,
            content={
                "error": "CONFLICTO",
                "mensaje": "El recurso ya existe o viola una restriccion",
                "detalles": {},
                "timestamp": ahora_lima().isoformat()
            }
        )

    @app.exception_handler(OperationalError)
    async def manejar_error_operacional(
        request: Request,
        exc: OperationalError
    ) -> JSONResponse:
        """
        Maneja errores operacionales de base de datos.
        Tipicamente ocurren por problemas de conexion.
        """
        logger.error(f"Error operacional de base de datos: {exc}")
        return JSONResponse(
            status_code=503,
            content={
                "error": "ERROR_BASE_DATOS",
                "mensaje": "Error de conexion a base de datos",
                "detalles": {},
                "timestamp": ahora_lima().isoformat()
            }
        )

    @app.exception_handler(Exception)
    async def manejar_excepcion_generica(
        request: Request,
        exc: Exception
    ) -> JSONResponse:
        """
        Maneja excepciones no esperadas.
        Loguea el stack trace completo pero no expone detalles al cliente.
        """
        logger.exception(f"Error interno no manejado: {exc}")
        return JSONResponse(
            status_code=500,
            content={
                "error": "ERROR_INTERNO",
                "mensaje": "Ha ocurrido un error interno",
                "detalles": {},
                "timestamp": ahora_lima().isoformat()
            }
        )
