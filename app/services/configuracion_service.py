"""
Servicio para configuración de negocio (horarios y excepciones).
"""
from datetime import date
from typing import List
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.excepciones import ErrorConflicto, ErrorNoEncontrado, ErrorProhibido
from app.models.fecha_excepcion import FechaExcepcion
from app.models.horario_negocio import HorarioNegocio
from app.schemas.configuracion import FechaExcepcionCrear, HorarioCrear
from app.utils.tiempo import ahora_lima


class ConfiguracionService:
    """Servicio para gestionar configuración de negocio (horarios y excepciones)."""

    def __init__(self, db: AsyncSession):
        """
        Inicializa el servicio con una sesión de base de datos.

        Args:
            db: Sesión async de SQLAlchemy
        """
        self.db = db

    # ==================== HORARIOS ====================

    async def configurar_horarios(
        self,
        negocio_id: UUID,
        horarios: List[HorarioCrear]
    ) -> List[HorarioNegocio]:
        """
        Configura los horarios de un negocio.

        Desactiva todos los horarios existentes y crea los nuevos.
        Esto permite reemplazar toda la configuración de horarios de una vez.

        Args:
            negocio_id: ID del negocio
            horarios: Lista de horarios a configurar

        Returns:
            Lista de horarios creados
        """
        # Desactivar horarios existentes
        await self.db.execute(
            update(HorarioNegocio)
            .where(HorarioNegocio.negocio_id == negocio_id)
            .values(activo=False)
        )

        # Crear nuevos horarios
        nuevos = []
        for h in horarios:
            horario = HorarioNegocio(
                negocio_id=negocio_id,
                dia_semana=h.dia_semana,
                hora_apertura=h.hora_apertura,
                hora_cierre=h.hora_cierre,
                activo=True
            )
            self.db.add(horario)
            nuevos.append(horario)

        await self.db.commit()

        # Refrescar para obtener IDs
        for horario in nuevos:
            await self.db.refresh(horario)

        return nuevos

    async def obtener_horarios(
        self,
        negocio_id: UUID,
        solo_activos: bool = True
    ) -> List[HorarioNegocio]:
        """
        Obtiene los horarios de un negocio.

        Args:
            negocio_id: ID del negocio
            solo_activos: Si True, solo retorna horarios activos

        Returns:
            Lista de horarios ordenados por día de la semana
        """
        query = (
            select(HorarioNegocio)
            .where(HorarioNegocio.negocio_id == negocio_id)
        )

        if solo_activos:
            query = query.where(HorarioNegocio.activo == True)

        query = query.order_by(HorarioNegocio.dia_semana)

        result = await self.db.execute(query)
        return list(result.scalars().all())

    # ==================== EXCEPCIONES ====================

    async def crear_excepcion(
        self,
        negocio_id: UUID,
        datos: FechaExcepcionCrear
    ) -> FechaExcepcion:
        """
        Crea una fecha de excepción para un negocio.

        Args:
            negocio_id: ID del negocio
            datos: Datos de la excepción a crear

        Returns:
            La excepción creada

        Raises:
            ErrorConflicto: Si ya existe una excepción para esa fecha
        """
        # Verificar que no exista
        existente = await self._excepcion_existe(negocio_id, datos.fecha_excepcion)
        if existente:
            raise ErrorConflicto(
                mensaje="Ya existe una excepción para esta fecha",
                detalles={"fecha_excepcion": str(datos.fecha_excepcion)}
            )

        excepcion = FechaExcepcion(
            negocio_id=negocio_id,
            fecha_excepcion=datos.fecha_excepcion,
            motivo=datos.motivo
        )

        self.db.add(excepcion)
        await self.db.commit()
        await self.db.refresh(excepcion)

        return excepcion

    async def listar_excepciones_futuras(
        self,
        negocio_id: UUID
    ) -> List[FechaExcepcion]:
        """
        Lista las fechas de excepción futuras de un negocio.

        Args:
            negocio_id: ID del negocio

        Returns:
            Lista de excepciones ordenadas por fecha
        """
        hoy = ahora_lima().date()

        result = await self.db.execute(
            select(FechaExcepcion)
            .where(FechaExcepcion.negocio_id == negocio_id)
            .where(FechaExcepcion.fecha_excepcion >= hoy)
            .order_by(FechaExcepcion.fecha_excepcion)
        )

        return list(result.scalars().all())

    async def obtener_excepcion_por_id(
        self,
        excepcion_id: UUID
    ) -> FechaExcepcion:
        """
        Obtiene una excepción por su ID.

        Args:
            excepcion_id: ID de la excepción

        Returns:
            La excepción encontrada

        Raises:
            ErrorNoEncontrado: Si la excepción no existe
        """
        result = await self.db.execute(
            select(FechaExcepcion).where(FechaExcepcion.id == excepcion_id)
        )
        excepcion = result.scalar_one_or_none()

        if excepcion is None:
            raise ErrorNoEncontrado(
                mensaje="Excepción no encontrada",
                detalles={"excepcion_id": str(excepcion_id)}
            )

        return excepcion

    async def eliminar_excepcion(
        self,
        excepcion_id: UUID,
        negocio_id: UUID
    ) -> None:
        """
        Elimina una fecha de excepción.

        Args:
            excepcion_id: ID de la excepción a eliminar
            negocio_id: ID del negocio (para verificación)

        Raises:
            ErrorNoEncontrado: Si la excepción no existe
            ErrorProhibido: Si la excepción no pertenece al negocio
        """
        excepcion = await self.obtener_excepcion_por_id(excepcion_id)

        # Verificar que pertenece al negocio
        if excepcion.negocio_id != negocio_id:
            raise ErrorProhibido(
                mensaje="La excepción no pertenece a este negocio",
                detalles={"excepcion_id": str(excepcion_id)}
            )

        await self.db.delete(excepcion)
        await self.db.commit()

    async def obtener_excepciones_en_rango(
        self,
        negocio_id: UUID,
        fecha_inicio: date,
        fecha_fin: date
    ) -> List[date]:
        """
        Obtiene las fechas de excepción en un rango de fechas.

        Útil para el cálculo de disponibilidad.

        Args:
            negocio_id: ID del negocio
            fecha_inicio: Fecha de inicio del rango
            fecha_fin: Fecha de fin del rango

        Returns:
            Lista de fechas de excepción en el rango
        """
        result = await self.db.execute(
            select(FechaExcepcion.fecha_excepcion)
            .where(FechaExcepcion.negocio_id == negocio_id)
            .where(FechaExcepcion.fecha_excepcion >= fecha_inicio)
            .where(FechaExcepcion.fecha_excepcion <= fecha_fin)
        )

        return [row[0] for row in result.all()]

    async def _excepcion_existe(
        self,
        negocio_id: UUID,
        fecha: date
    ) -> bool:
        """
        Verifica si existe una excepción para una fecha específica.

        Args:
            negocio_id: ID del negocio
            fecha: Fecha a verificar

        Returns:
            True si existe, False en caso contrario
        """
        result = await self.db.execute(
            select(FechaExcepcion.id)
            .where(FechaExcepcion.negocio_id == negocio_id)
            .where(FechaExcepcion.fecha_excepcion == fecha)
        )
        return result.scalar_one_or_none() is not None
