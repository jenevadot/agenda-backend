"""
Servicio de cálculo de disponibilidad.
Determina los slots de tiempo disponibles para reservar un servicio.
"""
from datetime import date, time, datetime, timedelta
from typing import Dict, List, Optional
from uuid import UUID

from sqlalchemy import select, update, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import (
    Servicio, Personal, Cita, HorarioNegocio, FechaExcepcion,
    servicio_personal, EstadoCita
)
from app.excepciones import ErrorNoEncontrado
from app.utils.tiempo import ahora_lima, generar_slots_tiempo, slots_se_solapan, ZONA_LIMA


class SlotInfo:
    """Información de un slot disponible."""

    def __init__(
        self,
        hora_inicio: time,
        hora_fin: time,
        personal_disponible: List[tuple[UUID, str]]
    ):
        """
        Inicializa un slot con información de personal disponible.

        Args:
            hora_inicio: Hora de inicio del slot
            hora_fin: Hora de fin del slot
            personal_disponible: Lista de tuplas (personal_id, personal_nombre)
        """
        self.hora_inicio = hora_inicio
        self.hora_fin = hora_fin
        self.personal_disponible = personal_disponible


class ResultadoDisponibilidad:
    """Resultado del cálculo de disponibilidad."""

    def __init__(
        self,
        servicio_id: UUID,
        servicio_nombre: str,
        duracion_minutos: int,
        slots_por_fecha: Dict[date, List[SlotInfo]]
    ):
        self.servicio_id = servicio_id
        self.servicio_nombre = servicio_nombre
        self.duracion_minutos = duracion_minutos
        self.slots_por_fecha = slots_por_fecha


class DisponibilidadService:
    """Servicio para cálculo de disponibilidad de citas."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def calcular_disponibilidad(
        self,
        negocio_id: UUID,
        servicio_id: UUID,
        fecha_inicio: date,
        fecha_fin: date,
        personal_id: Optional[UUID] = None
    ) -> ResultadoDisponibilidad:
        """
        Calcula los slots de tiempo disponibles para un servicio.

        Args:
            negocio_id: ID del negocio
            servicio_id: ID del servicio a reservar
            fecha_inicio: Fecha de inicio del rango a consultar
            fecha_fin: Fecha de fin del rango a consultar
            personal_id: ID del personal específico (opcional)

        Returns:
            ResultadoDisponibilidad con slots agrupados por fecha

        Raises:
            ErrorNoEncontrado: Si el servicio no existe
        """
        # 1. Limpiar ediciones expiradas (30 min) - RF-BE-015A
        await self._limpiar_ediciones_expiradas(negocio_id)

        # 2. Obtener información del servicio
        servicio = await self._obtener_servicio(servicio_id, negocio_id)
        if not servicio:
            raise ErrorNoEncontrado("Servicio no encontrado")

        duracion_min = servicio.duracion_minutos

        # 3. Obtener horarios del negocio (por día de semana)
        horarios = await self._obtener_horarios_por_dia(negocio_id)

        # 4. Obtener fechas de excepción en el rango
        fechas_excepcion = await self._obtener_excepciones(negocio_id, fecha_inicio, fecha_fin)
        excepciones_set = set(fechas_excepcion)

        # 5. Obtener personal calificado
        if personal_id:
            # Verificar que el personal puede realizar el servicio
            puede_servicio = await self._personal_puede_servicio(personal_id, servicio_id)
            if not puede_servicio:
                raise ErrorNoEncontrado("El personal no puede realizar este servicio")
            personal_ids = [personal_id]
            personal_info = await self._obtener_info_personal([personal_id])
        else:
            personal_ids = await self._obtener_personal_calificado(servicio_id, negocio_id)
            personal_info = await self._obtener_info_personal(personal_ids)

        if not personal_ids:
            # No hay personal calificado, retornar vacío
            return ResultadoDisponibilidad(
                servicio_id=servicio_id,
                servicio_nombre=servicio.nombre,
                duracion_minutos=duracion_min,
                slots_por_fecha={}
            )

        # 6. Obtener citas existentes en el rango
        citas = await self._obtener_citas_en_rango(
            negocio_id, fecha_inicio, fecha_fin, personal_ids
        )

        # 7. Generar slots disponibles por fecha
        slots_por_fecha: Dict[date, List[SlotInfo]] = {}
        fecha_actual = fecha_inicio
        ahora = ahora_lima()

        while fecha_actual <= fecha_fin:
            # Saltar excepciones
            if fecha_actual in excepciones_set:
                fecha_actual += timedelta(days=1)
                continue

            # Obtener horario del día (weekday: 0=Lunes, 6=Domingo)
            dia_semana = fecha_actual.weekday()
            if dia_semana not in horarios:
                fecha_actual += timedelta(days=1)
                continue

            horario = horarios[dia_semana]
            slots_dia: List[SlotInfo] = []

            # Generar slots base del día
            slots_base = generar_slots_tiempo(
                horario.hora_apertura,
                horario.hora_cierre,
                duracion_min,
                intervalo_min=30
            )

            for slot_hora in slots_base:
                slot_inicio = datetime.combine(fecha_actual, slot_hora, tzinfo=ZONA_LIMA)
                slot_fin = slot_inicio + timedelta(minutes=duracion_min)

                # No mostrar slots pasados
                if slot_inicio <= ahora:
                    continue

                # Recopilar TODOS los staff disponibles para este slot
                personal_disponible_slot = []

                for pid in personal_ids:
                    if self._slot_disponible(slot_inicio, slot_fin, pid, citas):
                        personal_disponible_slot.append((pid, personal_info.get(pid, "Desconocido")))

                        # Si se pidió un personal específico, solo incluir ese
                        if personal_id:
                            break

                # Agregar slot solo si hay al menos 1 staff disponible
                if personal_disponible_slot:
                    hora_fin_slot = (slot_inicio + timedelta(minutes=duracion_min)).time()
                    slot_info = SlotInfo(
                        hora_inicio=slot_hora,
                        hora_fin=hora_fin_slot,
                        personal_disponible=personal_disponible_slot
                    )
                    slots_dia.append(slot_info)

            if slots_dia:
                slots_por_fecha[fecha_actual] = slots_dia

            fecha_actual += timedelta(days=1)

        return ResultadoDisponibilidad(
            servicio_id=servicio_id,
            servicio_nombre=servicio.nombre,
            duracion_minutos=duracion_min,
            slots_por_fecha=slots_por_fecha
        )

    async def _limpiar_ediciones_expiradas(self, negocio_id: UUID) -> None:
        """
        RF-BE-015A: Revertir citas pending_update > 30 min a confirmada.
        Se ejecuta inline antes del cálculo de disponibilidad.
        """
        threshold = ahora_lima() - timedelta(minutes=30)
        await self.db.execute(
            update(Cita)
            .where(Cita.negocio_id == negocio_id)
            .where(Cita.estado == EstadoCita.PENDIENTE_ACTUALIZACION)
            .where(Cita.actualizado_en < threshold)
            .values(estado=EstadoCita.CONFIRMADA)
        )
        await self.db.commit()

    async def _obtener_servicio(self, servicio_id: UUID, negocio_id: UUID) -> Optional[Servicio]:
        """Obtiene el servicio por ID verificando que pertenece al negocio."""
        result = await self.db.execute(
            select(Servicio)
            .where(Servicio.id == servicio_id)
            .where(Servicio.negocio_id == negocio_id)
            .where(Servicio.activo == True)
        )
        return result.scalar_one_or_none()

    async def _obtener_horarios_por_dia(self, negocio_id: UUID) -> Dict[int, HorarioNegocio]:
        """Obtiene los horarios activos del negocio indexados por día de semana."""
        result = await self.db.execute(
            select(HorarioNegocio)
            .where(HorarioNegocio.negocio_id == negocio_id)
            .where(HorarioNegocio.activo == True)
        )
        horarios = result.scalars().all()
        return {h.dia_semana: h for h in horarios}

    async def _obtener_excepciones(
        self, negocio_id: UUID, fecha_inicio: date, fecha_fin: date
    ) -> List[date]:
        """Obtiene las fechas de excepción en el rango dado."""
        result = await self.db.execute(
            select(FechaExcepcion.fecha_excepcion)
            .where(FechaExcepcion.negocio_id == negocio_id)
            .where(FechaExcepcion.fecha_excepcion.between(fecha_inicio, fecha_fin))
        )
        return [row[0] for row in result.all()]

    async def _obtener_personal_calificado(
        self, servicio_id: UUID, negocio_id: UUID
    ) -> List[UUID]:
        """Obtiene IDs del personal calificado para el servicio."""
        result = await self.db.execute(
            select(Personal.id)
            .join(servicio_personal, Personal.id == servicio_personal.c.personal_id)
            .where(servicio_personal.c.servicio_id == servicio_id)
            .where(Personal.negocio_id == negocio_id)
            .where(Personal.activo == True)
        )
        return [row[0] for row in result.all()]

    async def _personal_puede_servicio(self, personal_id: UUID, servicio_id: UUID) -> bool:
        """Verifica si el personal está calificado para el servicio."""
        result = await self.db.execute(
            select(servicio_personal)
            .where(servicio_personal.c.servicio_id == servicio_id)
            .where(servicio_personal.c.personal_id == personal_id)
        )
        return result.first() is not None

    async def _obtener_info_personal(self, personal_ids: List[UUID]) -> Dict[UUID, str]:
        """Obtiene información (nombre) del personal por IDs."""
        if not personal_ids:
            return {}
        result = await self.db.execute(
            select(Personal.id, Personal.nombre)
            .where(Personal.id.in_(personal_ids))
        )
        return {row[0]: row[1] for row in result.all()}

    async def _obtener_citas_en_rango(
        self,
        negocio_id: UUID,
        fecha_inicio: date,
        fecha_fin: date,
        personal_ids: List[UUID]
    ) -> List[Cita]:
        """Obtiene las citas existentes en el rango para el personal dado."""
        # Convertir fechas a datetime para la consulta
        dt_inicio = datetime.combine(fecha_inicio, time.min, tzinfo=ZONA_LIMA)
        dt_fin = datetime.combine(fecha_fin, time.max, tzinfo=ZONA_LIMA)

        result = await self.db.execute(
            select(Cita)
            .where(Cita.negocio_id == negocio_id)
            .where(Cita.personal_id.in_(personal_ids))
            .where(Cita.estado.in_([
                EstadoCita.CONFIRMADA,
                EstadoCita.PENDIENTE_ACTUALIZACION
            ]))
            .where(Cita.fecha_hora_inicio >= dt_inicio)
            .where(Cita.fecha_hora_inicio <= dt_fin)
        )
        return list(result.scalars().all())

    def _slot_disponible(
        self,
        slot_inicio: datetime,
        slot_fin: datetime,
        personal_id: UUID,
        citas: List[Cita]
    ) -> bool:
        """
        Verifica si el slot no se solapa con citas existentes del personal.

        Args:
            slot_inicio: Inicio del slot a verificar
            slot_fin: Fin del slot a verificar
            personal_id: ID del personal
            citas: Lista de citas existentes

        Returns:
            True si el slot está disponible, False si hay solapamiento
        """
        for cita in citas:
            if cita.personal_id != personal_id:
                continue
            if slots_se_solapan(
                slot_inicio, slot_fin,
                cita.fecha_hora_inicio, cita.fecha_hora_fin
            ):
                return False
        return True
