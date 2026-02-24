"""
Router de negocios.
Endpoints para gestión de salones/negocios, horarios y excepciones.
"""
from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import obtener_db
from app.middleware.auth import obtener_usuario_actual
from app.models.horario_negocio import DIAS_SEMANA
from app.schemas.auth import UsuarioEnToken
from app.schemas.configuracion import (
    FechaExcepcionCrear,
    FechaExcepcionRespuesta,
    HorarioRespuesta,
    HorariosConfigurar,
)
from app.schemas.negocio import (
    NegocioActualizar,
    NegocioConDueno,
    NegocioCrear,
    NegocioPublicoRespuesta,
    NegocioRespuesta,
)
from app.services.configuracion_service import ConfiguracionService
from app.services.negocio_service import NegocioService

router = APIRouter(prefix="/negocios", tags=["Negocios"])


# ==================== CRUD NEGOCIOS ====================

@router.get(
    "/publicos",
    response_model=List[NegocioPublicoRespuesta],
    summary="Listar negocios públicos",
    description="Retorna todos los negocios activos ordenados alfabéticamente. No requiere autenticación.",
    responses={
        200: {"description": "Lista de negocios activos"},
    }
)
async def listar_negocios_publicos(
    db: AsyncSession = Depends(obtener_db)
) -> List[NegocioPublicoRespuesta]:
    """
    Endpoint público para descubrimiento de negocios.

    Retorna todos los salones/negocios activos en la plataforma,
    ordenados alfabéticamente por nombre. Usado en la página de
    directorio para que clientes puedan explorar opciones disponibles.

    No requiere autenticación y no incluye información sensible del dueño.
    """
    service = NegocioService(db)
    negocios = await service.listar_publicos()
    return [NegocioPublicoRespuesta.model_validate(n) for n in negocios]


@router.post(
    "/",
    response_model=NegocioConDueno,
    status_code=status.HTTP_201_CREATED,
    summary="Crear negocio",
    description="Crea un nuevo negocio. El usuario autenticado se convierte en dueño."
)
async def crear_negocio(
    datos: NegocioCrear,
    usuario: UsuarioEnToken = Depends(obtener_usuario_actual),
    db: AsyncSession = Depends(obtener_db)
) -> NegocioConDueno:
    """
    Crea un nuevo negocio.

    El usuario autenticado se convierte automáticamente en dueño del negocio.
    Se genera un slug único a partir del nombre para URLs amigables.
    """
    service = NegocioService(db)
    negocio = await service.crear_negocio(datos, usuario.id)
    return negocio


@router.get(
    "/",
    response_model=List[NegocioRespuesta],
    summary="Listar mis negocios",
    description="Lista todos los negocios donde el usuario autenticado es dueño."
)
async def listar_mis_negocios(
    usuario: UsuarioEnToken = Depends(obtener_usuario_actual),
    db: AsyncSession = Depends(obtener_db)
) -> List[NegocioRespuesta]:
    """
    Lista los negocios del usuario autenticado.

    Retorna todos los negocios donde el usuario es dueño,
    ordenados por fecha de creación (más reciente primero).
    """
    service = NegocioService(db)
    return await service.listar_por_dueno(usuario.id)


@router.get(
    "/{negocio_id}",
    response_model=NegocioRespuesta,
    summary="Obtener negocio",
    description="Obtiene información pública de un negocio. No requiere autenticación."
)
async def obtener_negocio(
    negocio_id: UUID,
    db: AsyncSession = Depends(obtener_db)
) -> NegocioRespuesta:
    """
    Obtiene información pública de un negocio.

    Este endpoint es público y no requiere autenticación.
    Permite a los clientes ver información del negocio antes de reservar.
    """
    service = NegocioService(db)
    return await service.obtener_por_id(negocio_id)


@router.put(
    "/{negocio_id}",
    response_model=NegocioRespuesta,
    summary="Actualizar negocio",
    description="Actualiza un negocio existente. Solo el dueño puede hacerlo."
)
async def actualizar_negocio(
    negocio_id: UUID,
    datos: NegocioActualizar,
    usuario: UsuarioEnToken = Depends(obtener_usuario_actual),
    db: AsyncSession = Depends(obtener_db)
) -> NegocioRespuesta:
    """
    Actualiza un negocio.

    Solo el dueño del negocio puede realizar actualizaciones.
    Si se actualiza el nombre, se regenera el slug automáticamente.
    """
    service = NegocioService(db)
    return await service.actualizar(negocio_id, datos, usuario.id)


# ==================== HORARIOS DE NEGOCIO ====================

def _convertir_horario_a_respuesta(horario) -> HorarioRespuesta:
    """Convierte un modelo HorarioNegocio a HorarioRespuesta con el nombre del día."""
    return HorarioRespuesta(
        id=horario.id,
        dia_semana=horario.dia_semana,
        dia_nombre=DIAS_SEMANA.get(horario.dia_semana, "Desconocido"),
        hora_apertura=horario.hora_apertura,
        hora_cierre=horario.hora_cierre,
        activo=horario.activo
    )


@router.get(
    "/{negocio_id}/horarios",
    response_model=List[HorarioRespuesta],
    summary="Obtener horarios",
    description="Obtiene los horarios del negocio. Endpoint público."
)
async def obtener_horarios(
    negocio_id: UUID,
    db: AsyncSession = Depends(obtener_db)
) -> List[HorarioRespuesta]:
    """
    Obtiene los horarios activos del negocio.

    Este endpoint es público y no requiere autenticación.
    Retorna los horarios ordenados por día de la semana (Lunes a Domingo).
    """
    service = ConfiguracionService(db)
    horarios = await service.obtener_horarios(negocio_id)
    return [_convertir_horario_a_respuesta(h) for h in horarios]


@router.post(
    "/{negocio_id}/horarios",
    response_model=List[HorarioRespuesta],
    summary="Configurar horarios",
    description="Configura los horarios del negocio. Solo el dueño."
)
async def configurar_horarios(
    negocio_id: UUID,
    datos: HorariosConfigurar,
    usuario: UsuarioEnToken = Depends(obtener_usuario_actual),
    db: AsyncSession = Depends(obtener_db)
) -> List[HorarioRespuesta]:
    """
    Configura los horarios del negocio.

    Solo el dueño del negocio puede configurar los horarios.
    Esta operación reemplaza todos los horarios existentes.
    """
    # Verificar que el usuario es dueño del negocio
    negocio_service = NegocioService(db)
    await negocio_service.verificar_dueno(negocio_id, usuario.id)

    service = ConfiguracionService(db)
    horarios = await service.configurar_horarios(negocio_id, datos.horarios)
    return [_convertir_horario_a_respuesta(h) for h in horarios]


# ==================== FECHAS DE EXCEPCIÓN ====================

@router.get(
    "/{negocio_id}/excepciones",
    response_model=List[FechaExcepcionRespuesta],
    summary="Listar excepciones",
    description="Lista fechas de excepción futuras. Endpoint público."
)
async def listar_excepciones(
    negocio_id: UUID,
    db: AsyncSession = Depends(obtener_db)
) -> List[FechaExcepcionRespuesta]:
    """
    Lista las fechas de excepción futuras del negocio.

    Este endpoint es público y no requiere autenticación.
    Solo retorna excepciones con fecha igual o posterior a hoy.
    """
    service = ConfiguracionService(db)
    return await service.listar_excepciones_futuras(negocio_id)


@router.post(
    "/{negocio_id}/excepciones",
    response_model=FechaExcepcionRespuesta,
    status_code=status.HTTP_201_CREATED,
    summary="Crear excepción",
    description="Crea una fecha de excepción. Solo el dueño."
)
async def crear_excepcion(
    negocio_id: UUID,
    datos: FechaExcepcionCrear,
    usuario: UsuarioEnToken = Depends(obtener_usuario_actual),
    db: AsyncSession = Depends(obtener_db)
) -> FechaExcepcionRespuesta:
    """
    Crea una fecha de excepción para el negocio.

    Solo el dueño del negocio puede crear excepciones.
    La fecha debe ser hoy o una fecha futura.
    """
    # Verificar que el usuario es dueño del negocio
    negocio_service = NegocioService(db)
    await negocio_service.verificar_dueno(negocio_id, usuario.id)

    service = ConfiguracionService(db)
    return await service.crear_excepcion(negocio_id, datos)


@router.delete(
    "/{negocio_id}/excepciones/{excepcion_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Eliminar excepción",
    description="Elimina una fecha de excepción. Solo el dueño."
)
async def eliminar_excepcion(
    negocio_id: UUID,
    excepcion_id: UUID,
    usuario: UsuarioEnToken = Depends(obtener_usuario_actual),
    db: AsyncSession = Depends(obtener_db)
) -> None:
    """
    Elimina una fecha de excepción.

    Solo el dueño del negocio puede eliminar excepciones.
    """
    # Verificar que el usuario es dueño del negocio
    negocio_service = NegocioService(db)
    await negocio_service.verificar_dueno(negocio_id, usuario.id)

    service = ConfiguracionService(db)
    await service.eliminar_excepcion(excepcion_id, negocio_id)
