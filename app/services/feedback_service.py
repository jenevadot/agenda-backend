"""
Servicio de feedback de citas.
Permite a los clientes dejar feedback sobre su experiencia en una cita.
"""
from typing import Optional
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models import Cita, EstadoCita
from app.models.feedback_cita import FeedbackCita
from app.schemas.cita import FeedbackCrear, FeedbackRespuesta
from app.utils.tiempo import ahora_lima
from app.excepciones import ErrorConflicto, ErrorNoEncontrado, ErrorProhibido, ErrorValidacion


class FeedbackService:
    """Servicio para gestión de feedback de citas."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def crear_feedback(
        self,
        cita_id: UUID,
        usuario_id: UUID,
        datos: FeedbackCrear
    ) -> FeedbackRespuesta:
        """
        Crea el feedback de una cita.

        Validaciones:
        - La cita debe existir y pertenecer al usuario.
        - La cita no debe estar cancelada ni en estado no_show.
        - La cita ya debe haber terminado (fecha_hora_fin < ahora).
        - No debe existir feedback previo para la cita.

        Args:
            cita_id: ID de la cita
            usuario_id: ID del usuario autenticado
            datos: Datos del feedback

        Returns:
            FeedbackRespuesta creado

        Raises:
            ErrorNoEncontrado: Si la cita no existe
            ErrorProhibido: Si la cita no pertenece al usuario
            ErrorValidacion: Si la cita no es elegible para feedback
            ErrorConflicto: Si ya existe feedback para la cita
        """
        # Obtener la cita con su feedback
        result = await self.db.execute(
            select(Cita)
            .options(selectinload(Cita.feedback))
            .where(Cita.id == cita_id)
        )
        cita = result.scalar_one_or_none()
        if not cita:
            raise ErrorNoEncontrado("Cita no encontrada")

        # Verificar propiedad
        if cita.usuario_id != usuario_id:
            raise ErrorProhibido("No tiene permiso para dejar feedback en esta cita")

        # Verificar estado elegible
        estados_no_elegibles = [EstadoCita.CANCELADA, EstadoCita.NO_SHOW]
        if cita.estado in estados_no_elegibles:
            raise ErrorValidacion(
                f"No se puede dejar feedback en una cita con estado '{cita.estado.value}'"
            )

        # Verificar que la cita ya terminó
        ahora = ahora_lima()
        if cita.fecha_hora_fin >= ahora:
            raise ErrorValidacion("Solo se puede dejar feedback en citas que ya terminaron")

        # Verificar unicidad
        if cita.feedback is not None:
            raise ErrorConflicto("Esta cita ya tiene feedback registrado")

        # Crear feedback
        feedback = FeedbackCita(
            cita_id=cita_id,
            satisfaccion=datos.satisfaccion.value,
            motivos=[m.value for m in datos.motivos],
            recomienda=datos.recomienda,
            comentario=datos.comentario,
        )
        self.db.add(feedback)
        await self.db.commit()
        await self.db.refresh(feedback)

        return FeedbackRespuesta(
            id=feedback.id,
            cita_id=feedback.cita_id,
            satisfaccion=feedback.satisfaccion,
            motivos=feedback.motivos,
            recomienda=feedback.recomienda,
            comentario=feedback.comentario,
            creado_en=feedback.creado_en
        )

    async def obtener_feedback_cita(
        self,
        cita_id: UUID
    ) -> Optional[FeedbackRespuesta]:
        """
        Obtiene el feedback de una cita, si existe.

        Args:
            cita_id: ID de la cita

        Returns:
            FeedbackRespuesta o None si no existe
        """
        result = await self.db.execute(
            select(FeedbackCita)
            .where(FeedbackCita.cita_id == cita_id)
        )
        feedback = result.scalar_one_or_none()
        if not feedback:
            return None

        return FeedbackRespuesta(
            id=feedback.id,
            cita_id=feedback.cita_id,
            satisfaccion=feedback.satisfaccion,
            motivos=feedback.motivos,
            recomienda=feedback.recomienda,
            comentario=feedback.comentario,
            creado_en=feedback.creado_en
        )
