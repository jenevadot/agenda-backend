"""
Servicio de reserva de citas.
Implementa el flujo completo de reserva con prevención de doble booking
usando idempotencia y bloqueo optimista.
También incluye gestión de citas: listar, cancelar y editar.
"""
from datetime import timedelta
from typing import List, Optional, Tuple
from uuid import UUID

from sqlalchemy import select, text, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models import (
    Cita, Servicio, Personal, EstadoCita, ClaveIdempotencia,
    servicio_personal, Negocio
)
from app.schemas.cita import CitaCrear, CitaRespuesta
from app.utils.idempotencia import calcular_hash_solicitud
from app.utils.codigo_confirmacion import generar_codigo_confirmacion
from app.utils.tiempo import ahora_lima, ZONA_LIMA
from app.excepciones import ErrorConflicto, ErrorNoEncontrado, ErrorValidacion, ErrorProhibido


class CitaService:
    """Servicio para gestión de citas."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def crear_cita(
        self,
        negocio_id: UUID,
        datos: CitaCrear,
        clave_idempotencia: str,
        usuario_id: Optional[UUID] = None
    ) -> Tuple[CitaRespuesta, int]:
        """
        Crea una nueva cita con prevención de doble reserva.

        Flujo:
        1. Limpiar idempotencia expirada
        2. Verificar idempotencia (retorna cacheado si existe)
        3. Obtener servicio y calcular duración
        4. Determinar personal (asignación automática si no especificado)
        5. Bloquear y validar slot (SELECT FOR UPDATE)
        6. Crear cita
        7. Guardar idempotencia

        Args:
            negocio_id: ID del negocio
            datos: Datos de la cita a crear
            clave_idempotencia: Clave única de idempotencia
            usuario_id: ID del usuario autenticado (opcional)

        Returns:
            Tupla de (CitaRespuesta, status_code)

        Raises:
            ErrorNoEncontrado: Si el servicio no existe
            ErrorValidacion: Si el personal no puede realizar el servicio
            ErrorConflicto: Si el slot ya no está disponible
        """
        # 1. Limpiar expirados
        await self._limpiar_claves_expiradas()

        # 2. Verificar idempotencia
        hash_solicitud = calcular_hash_solicitud(datos.model_dump(mode='json'))
        respuesta_cacheada = await self._verificar_idempotencia(
            clave_idempotencia, hash_solicitud
        )
        if respuesta_cacheada:
            status, body = respuesta_cacheada
            return CitaRespuesta(**body), status

        # 3. Obtener servicio
        servicio = await self._obtener_servicio(datos.servicio_id, negocio_id)
        if not servicio:
            raise ErrorNoEncontrado("Servicio no encontrado")

        duracion = servicio.duracion_minutos
        fecha_hora_fin = datos.fecha_hora_cita + timedelta(minutes=duracion)

        # 4. Determinar personal
        if datos.personal_id:
            personal_id = datos.personal_id
            # Verificar que personal pertenece al negocio y puede hacer el servicio
            if not await self._personal_puede_servicio(personal_id, datos.servicio_id, negocio_id):
                raise ErrorValidacion("El personal no puede realizar este servicio")
        else:
            # Asignación automática
            personal_id = await self._asignar_personal_automatico(
                negocio_id, datos.servicio_id,
                datos.fecha_hora_cita, fecha_hora_fin
            )
            if not personal_id:
                raise ErrorConflicto(
                    "No hay personal disponible para este horario",
                    {"fecha_hora": str(datos.fecha_hora_cita)}
                )

        # 5. Bloquear y validar slot
        slot_disponible = await self._bloquear_y_validar_slot(
            personal_id, datos.fecha_hora_cita, fecha_hora_fin
        )
        if not slot_disponible:
            raise ErrorConflicto(
                "El horario seleccionado ya no está disponible",
                {
                    "fecha_hora": str(datos.fecha_hora_cita),
                    "personal_id": str(personal_id)
                }
            )

        # 6. Crear cita
        cita = Cita(
            negocio_id=negocio_id,
            usuario_id=usuario_id,
            servicio_id=datos.servicio_id,
            personal_id=personal_id,
            fecha_hora_inicio=datos.fecha_hora_cita,
            fecha_hora_fin=fecha_hora_fin,
            cliente_nombre=datos.cliente_nombre,
            cliente_email=datos.cliente_email,
            cliente_telefono=datos.cliente_telefono,
            estado=EstadoCita.CONFIRMADA,
            numero_confirmacion=generar_codigo_confirmacion()
        )
        self.db.add(cita)
        await self.db.flush()

        # Cargar relaciones para respuesta
        await self.db.refresh(cita, ['servicio', 'personal', 'negocio', 'feedback'])

        respuesta = self._cita_a_respuesta(cita)
        status_code = 201

        # 7. Guardar idempotencia
        await self._guardar_idempotencia(
            clave_idempotencia,
            hash_solicitud,
            status_code,
            respuesta.model_dump(mode='json')
        )

        await self.db.commit()
        return respuesta, status_code

    async def obtener_cita(
        self,
        cita_id: UUID,
        negocio_id: UUID
    ) -> Cita:
        """Obtiene una cita por ID con todas sus relaciones."""
        result = await self.db.execute(
            select(Cita)
            .options(
                selectinload(Cita.servicio),
                selectinload(Cita.personal),
                selectinload(Cita.negocio),
                selectinload(Cita.feedback)
            )
            .where(Cita.id == cita_id)
            .where(Cita.negocio_id == negocio_id)
        )
        cita = result.scalar_one_or_none()
        if not cita:
            raise ErrorNoEncontrado("Cita no encontrada")
        return cita

    async def cancelar_cita(
        self,
        cita_id: UUID,
        negocio_id: UUID,
        usuario_id: Optional[UUID] = None
    ) -> Cita:
        """
        Cancela una cita existente.

        Args:
            cita_id: ID de la cita
            negocio_id: ID del negocio
            usuario_id: ID del usuario que cancela (para verificar permisos)

        Returns:
            Cita actualizada
        """
        cita = await self.obtener_cita(cita_id, negocio_id)

        # Verificar que la cita puede ser cancelada
        if cita.estado in [EstadoCita.CANCELADA, EstadoCita.COMPLETADA]:
            raise ErrorConflicto(
                f"No se puede cancelar una cita con estado '{cita.estado.value}'"
            )

        cita.estado = EstadoCita.CANCELADA
        await self.db.commit()
        await self.db.refresh(cita, ['servicio', 'personal', 'negocio'])
        return cita

    async def _limpiar_claves_expiradas(self) -> None:
        """Elimina registros de idempotencia expirados."""
        ahora = ahora_lima()
        await self.db.execute(
            select(ClaveIdempotencia)
            .where(ClaveIdempotencia.expira_en < ahora)
        )
        # Delete expirados
        result = await self.db.execute(
            text("DELETE FROM claves_idempotencia WHERE expira_en < :ahora"),
            {"ahora": ahora}
        )

    async def _verificar_idempotencia(
        self,
        clave: str,
        hash_solicitud: str
    ) -> Optional[Tuple[int, dict]]:
        """
        Verifica si la clave de idempotencia ya existe y es válida.

        Returns:
            (status_code, response_body) si existe, None si no
        """
        result = await self.db.execute(
            select(ClaveIdempotencia)
            .where(ClaveIdempotencia.clave_idempotencia == clave)
            .where(ClaveIdempotencia.expira_en > ahora_lima())
        )
        registro = result.scalar_one_or_none()

        if registro:
            if registro.hash_solicitud != hash_solicitud:
                raise ErrorConflicto(
                    "Clave de idempotencia ya usada con solicitud diferente"
                )
            return (registro.estado_respuesta, registro.cuerpo_respuesta)

        return None

    async def _guardar_idempotencia(
        self,
        clave: str,
        hash_solicitud: str,
        estado: int,
        cuerpo: dict
    ) -> None:
        """Guarda un registro de idempotencia."""
        registro = ClaveIdempotencia(
            clave_idempotencia=clave,
            hash_solicitud=hash_solicitud,
            estado_respuesta=estado,
            cuerpo_respuesta=cuerpo
        )
        self.db.add(registro)

    async def _obtener_servicio(
        self,
        servicio_id: UUID,
        negocio_id: UUID
    ) -> Optional[Servicio]:
        """Obtiene el servicio por ID verificando que pertenece al negocio."""
        result = await self.db.execute(
            select(Servicio)
            .where(Servicio.id == servicio_id)
            .where(Servicio.negocio_id == negocio_id)
            .where(Servicio.activo == True)
        )
        return result.scalar_one_or_none()

    async def _personal_puede_servicio(
        self,
        personal_id: UUID,
        servicio_id: UUID,
        negocio_id: UUID
    ) -> bool:
        """Verifica si el personal está calificado para el servicio."""
        result = await self.db.execute(
            select(Personal)
            .join(servicio_personal, Personal.id == servicio_personal.c.personal_id)
            .where(servicio_personal.c.servicio_id == servicio_id)
            .where(Personal.id == personal_id)
            .where(Personal.negocio_id == negocio_id)
            .where(Personal.activo == True)
        )
        return result.first() is not None

    async def _asignar_personal_automatico(
        self,
        negocio_id: UUID,
        servicio_id: UUID,
        fecha_hora_inicio,
        fecha_hora_fin
    ) -> Optional[UUID]:
        """
        Asigna automáticamente el personal con menos citas ese día.
        RF-BE-027: Balanceo de carga entre personal.
        """
        fecha = fecha_hora_inicio.date()

        result = await self.db.execute(
            text("""
                SELECT p.id, COUNT(c.id) as cantidad_citas
                FROM personal p
                JOIN servicio_personal sp ON p.id = sp.personal_id
                LEFT JOIN citas c ON p.id = c.personal_id
                    AND DATE(c.fecha_hora_inicio AT TIME ZONE 'America/Lima') = :fecha
                    AND c.estado IN ('confirmada', 'pendiente_actualizacion')
                WHERE sp.servicio_id = :servicio_id
                    AND p.activo = TRUE
                    AND p.negocio_id = :negocio_id
                    AND NOT EXISTS (
                        SELECT 1 FROM citas c2
                        WHERE c2.personal_id = p.id
                            AND c2.estado IN ('confirmada', 'pendiente_actualizacion')
                            AND c2.fecha_hora_inicio < :fecha_fin
                            AND c2.fecha_hora_fin > :fecha_inicio
                    )
                GROUP BY p.id
                ORDER BY cantidad_citas ASC
                LIMIT 1
            """),
            {
                "servicio_id": str(servicio_id),
                "negocio_id": str(negocio_id),
                "fecha": fecha,
                "fecha_inicio": fecha_hora_inicio,
                "fecha_fin": fecha_hora_fin
            }
        )
        row = result.first()
        return row[0] if row else None

    async def _bloquear_y_validar_slot(
        self,
        personal_id: UUID,
        fecha_hora_inicio,
        fecha_hora_fin
    ) -> bool:
        """
        Bloquea filas y verifica que no hay solapamiento.
        Usa SELECT FOR UPDATE para serializar acceso concurrente.

        Returns:
            True si el slot está disponible, False si hay conflicto
        """
        result = await self.db.execute(
            select(Cita)
            .where(Cita.personal_id == personal_id)
            .where(Cita.estado.in_([EstadoCita.CONFIRMADA, EstadoCita.PENDIENTE_ACTUALIZACION]))
            .where(Cita.fecha_hora_inicio < fecha_hora_fin)
            .where(Cita.fecha_hora_fin > fecha_hora_inicio)
            .with_for_update()
        )
        citas_conflicto = result.scalars().all()
        return len(citas_conflicto) == 0

    def _cita_a_respuesta(self, cita: Cita) -> CitaRespuesta:
        """Convierte modelo Cita a schema CitaRespuesta."""
        from app.schemas.cita import NegocioEnCita, ServicioEnCita, PersonalEnCita

        return CitaRespuesta(
            id=cita.id,
            numero_confirmacion=cita.numero_confirmacion,
            estado=cita.estado.value,
            cliente_nombre=cita.cliente_nombre,
            cliente_email=cita.cliente_email,
            cliente_telefono=cita.cliente_telefono,
            fecha_hora_inicio=cita.fecha_hora_inicio,
            fecha_hora_fin=cita.fecha_hora_fin,
            negocio=NegocioEnCita(
                id=cita.negocio.id,
                nombre=cita.negocio.nombre,
                slug=cita.negocio.slug
            ),
            servicio=ServicioEnCita(
                id=cita.servicio.id,
                nombre=cita.servicio.nombre,
                duracion_minutos=cita.servicio.duracion_minutos
            ),
            personal=PersonalEnCita(
                id=cita.personal.id,
                nombre=cita.personal.nombre
            ),
            tiene_feedback=cita.feedback is not None,
            creado_en=cita.creado_en,
            actualizado_en=cita.actualizado_en
        )

    # ==========================================================
    # Métodos de gestión de citas (BE-026)
    # ==========================================================

    async def listar_citas_usuario(
        self,
        usuario_id: UUID,
        estado: Optional[str] = None,
        pagina: int = 1,
        por_pagina: int = 20
    ) -> Tuple[List[Cita], int]:
        """
        Lista citas del usuario con paginación y filtro de estado.
        RF-BE-031, RF-BE-032

        Args:
            usuario_id: ID del usuario
            estado: Filtrar por estado (opcional)
            pagina: Número de página (default 1)
            por_pagina: Elementos por página (default 20)

        Returns:
            Tupla de (lista de citas, total de elementos)
        """
        query = (
            select(Cita)
            .options(
                selectinload(Cita.servicio),
                selectinload(Cita.personal),
                selectinload(Cita.negocio),
                selectinload(Cita.feedback)
            )
            .where(Cita.usuario_id == usuario_id)
            .order_by(Cita.fecha_hora_inicio.desc())
        )

        if estado:
            query = query.where(Cita.estado == estado)

        # Contar total
        count_query = select(func.count()).select_from(
            select(Cita)
            .where(Cita.usuario_id == usuario_id)
            .where(Cita.estado == estado if estado else True)
            .subquery()
        )
        total_result = await self.db.execute(count_query)
        total = total_result.scalar() or 0

        # Paginación
        query = query.offset((pagina - 1) * por_pagina).limit(por_pagina)
        result = await self.db.execute(query)

        return list(result.scalars().all()), total

    async def listar_citas_negocio(
        self,
        negocio_id: UUID,
        fecha_inicio: Optional[str] = None,
        fecha_fin: Optional[str] = None,
        estado: Optional[str] = None,
        pagina: int = 1,
        por_pagina: int = 50
    ) -> Tuple[List[Cita], int]:
        """
        Lista citas de un negocio con filtros.

        Args:
            negocio_id: ID del negocio
            fecha_inicio: Filtrar desde fecha (YYYY-MM-DD)
            fecha_fin: Filtrar hasta fecha (YYYY-MM-DD)
            estado: Filtrar por estado
            pagina: Número de página
            por_pagina: Elementos por página

        Returns:
            Tupla de (lista de citas, total)
        """
        query = (
            select(Cita)
            .options(
                selectinload(Cita.servicio),
                selectinload(Cita.personal),
                selectinload(Cita.negocio),
                selectinload(Cita.feedback)
            )
            .where(Cita.negocio_id == negocio_id)
            .order_by(Cita.fecha_hora_inicio.desc())
        )

        if estado:
            query = query.where(Cita.estado == estado)

        if fecha_inicio:
            from datetime import datetime
            fecha_inicio_dt = datetime.fromisoformat(fecha_inicio)
            query = query.where(Cita.fecha_hora_inicio >= fecha_inicio_dt)

        if fecha_fin:
            from datetime import datetime
            fecha_fin_dt = datetime.fromisoformat(fecha_fin)
            query = query.where(Cita.fecha_hora_inicio <= fecha_fin_dt)

        # Contar
        count_subquery = query.subquery()
        count_query = select(func.count()).select_from(count_subquery)
        total_result = await self.db.execute(count_query)
        total = total_result.scalar() or 0

        # Paginación
        query = query.offset((pagina - 1) * por_pagina).limit(por_pagina)
        result = await self.db.execute(query)

        return list(result.scalars().all()), total

    async def verificar_es_dueno(
        self,
        negocio_id: UUID,
        usuario_id: UUID
    ) -> bool:
        """
        Verifica si el usuario es dueño del negocio.

        Args:
            negocio_id: ID del negocio
            usuario_id: ID del usuario

        Returns:
            True si es dueño, False si no
        """
        result = await self.db.execute(
            select(Negocio)
            .where(Negocio.id == negocio_id)
            .where(Negocio.dueno_id == usuario_id)
        )
        return result.scalar_one_or_none() is not None

    async def cancelar_cita_con_validacion(
        self,
        cita_id: UUID,
        negocio_id: UUID,
        usuario_id: UUID,
        es_dueno: bool = False
    ) -> Cita:
        """
        Cancela una cita con validación de autorización.
        RF-BE-034, RF-BE-035, RF-BE-036

        Args:
            cita_id: ID de la cita
            negocio_id: ID del negocio
            usuario_id: ID del usuario que cancela
            es_dueno: Si el usuario es dueño del negocio

        Returns:
            Cita cancelada

        Raises:
            ErrorProhibido: Si no tiene permiso para cancelar
            ErrorValidacion: Si la cita no puede ser cancelada
        """
        cita = await self.obtener_cita(cita_id, negocio_id)

        # Verificar autorización
        if not es_dueno and cita.usuario_id != usuario_id:
            raise ErrorProhibido("No tiene permiso para cancelar esta cita")

        # Verificar estado
        if cita.estado not in [EstadoCita.PENDIENTE, EstadoCita.CONFIRMADA, EstadoCita.PENDIENTE_ACTUALIZACION]:
            raise ErrorValidacion(
                f"Solo se pueden cancelar citas pendientes o confirmadas, estado actual: {cita.estado.value}"
            )

        # Verificar tiempo mínimo (2 horas) - RF-BE-036
        ahora = ahora_lima()
        tiempo_hasta_cita = cita.fecha_hora_inicio - ahora
        cancelacion_tardia = tiempo_hasta_cita < timedelta(hours=2)
        # La cancelación tardía se permite pero se puede registrar para estadísticas

        cita.estado = EstadoCita.CANCELADA
        await self.db.commit()
        await self.db.refresh(cita, ['servicio', 'personal', 'negocio'])
        return cita

    async def iniciar_edicion(
        self,
        cita_id: UUID,
        negocio_id: UUID,
        usuario_id: UUID,
        nueva_fecha_hora: Optional[str] = None,
        nuevo_personal_id: Optional[UUID] = None
    ) -> Cita:
        """
        Inicia el proceso de edición de una cita.
        Cambia estado a pending_update pero mantiene el slot original.
        RF-BE-037, RF-BE-038

        Args:
            cita_id: ID de la cita
            negocio_id: ID del negocio
            usuario_id: ID del usuario
            nueva_fecha_hora: Nueva fecha/hora (ISO format)
            nuevo_personal_id: Nuevo personal asignado (opcional)

        Returns:
            Cita en estado pendiente_actualizacion

        Raises:
            ErrorProhibido: Si no tiene permiso
            ErrorValidacion: Si la cita no puede ser editada
            ErrorConflicto: Si el nuevo horario no está disponible
        """
        from datetime import datetime

        cita = await self.obtener_cita(cita_id, negocio_id)

        # Verificar propiedad
        if cita.usuario_id != usuario_id:
            raise ErrorProhibido("No tiene permiso para editar esta cita")

        # Verificar estado
        if cita.estado not in [EstadoCita.PENDIENTE, EstadoCita.CONFIRMADA]:
            raise ErrorValidacion(
                "Solo se pueden editar citas pendientes o confirmadas"
            )

        # Si se proporciona nueva fecha, validar disponibilidad del nuevo slot
        if nueva_fecha_hora:
            nueva_fecha_hora_dt = datetime.fromisoformat(nueva_fecha_hora.replace('Z', '+00:00'))
            personal_id = nuevo_personal_id or cita.personal_id
            duracion = cita.servicio.duracion_minutos
            nueva_fecha_hora_fin = nueva_fecha_hora_dt + timedelta(minutes=duracion)

            if not await self._slot_disponible_para_edicion(
                cita.id, personal_id, nueva_fecha_hora_dt, nueva_fecha_hora_fin
            ):
                raise ErrorConflicto(
                    "El nuevo horario no está disponible",
                    {"fecha_hora": nueva_fecha_hora}
                )

        # Cambiar estado a pendiente de actualización
        cita.estado = EstadoCita.PENDIENTE_ACTUALIZACION
        await self.db.commit()
        await self.db.refresh(cita, ['servicio', 'personal', 'negocio'])

        return cita

    async def confirmar_edicion(
        self,
        cita_id: UUID,
        negocio_id: UUID,
        usuario_id: UUID,
        nueva_fecha_hora: str,
        nuevo_personal_id: Optional[UUID] = None
    ) -> Cita:
        """
        Confirma la edición actualizando los datos de la cita.
        RF-BE-039

        Args:
            cita_id: ID de la cita
            negocio_id: ID del negocio
            usuario_id: ID del usuario
            nueva_fecha_hora: Nueva fecha/hora (ISO format)
            nuevo_personal_id: Nuevo personal (opcional)

        Returns:
            Cita actualizada

        Raises:
            ErrorProhibido: Si no tiene permiso
            ErrorValidacion: Si la cita no está en proceso de edición
            ErrorConflicto: Si el slot ya no está disponible
        """
        from datetime import datetime

        cita = await self.obtener_cita(cita_id, negocio_id)

        if cita.usuario_id != usuario_id:
            raise ErrorProhibido("No tiene permiso para editar esta cita")

        if cita.estado != EstadoCita.PENDIENTE_ACTUALIZACION:
            raise ErrorValidacion("La cita no está en proceso de edición")

        nueva_fecha_hora_dt = datetime.fromisoformat(nueva_fecha_hora.replace('Z', '+00:00'))
        personal_id = nuevo_personal_id or cita.personal_id
        duracion = cita.servicio.duracion_minutos
        nueva_fecha_hora_fin = nueva_fecha_hora_dt + timedelta(minutes=duracion)

        # Re-validar disponibilidad con bloqueo
        disponible = await self._bloquear_y_validar_slot_edicion(
            cita.id, personal_id, nueva_fecha_hora_dt, nueva_fecha_hora_fin
        )
        if not disponible:
            raise ErrorConflicto(
                "El nuevo horario ya no está disponible",
                {"fecha_hora": nueva_fecha_hora}
            )

        # Actualizar cita
        cita.fecha_hora_inicio = nueva_fecha_hora_dt
        cita.fecha_hora_fin = nueva_fecha_hora_fin
        if nuevo_personal_id:
            cita.personal_id = nuevo_personal_id
        cita.estado = EstadoCita.CONFIRMADA

        await self.db.commit()
        await self.db.refresh(cita, ['servicio', 'personal', 'negocio'])
        return cita

    async def cancelar_edicion(
        self,
        cita_id: UUID,
        negocio_id: UUID,
        usuario_id: UUID
    ) -> Cita:
        """
        Cancela el proceso de edición y revierte a confirmada.
        RF-BE-040

        Args:
            cita_id: ID de la cita
            negocio_id: ID del negocio
            usuario_id: ID del usuario

        Returns:
            Cita revertida a estado confirmada

        Raises:
            ErrorProhibido: Si no tiene permiso
            ErrorValidacion: Si la cita no está en proceso de edición
        """
        cita = await self.obtener_cita(cita_id, negocio_id)

        if cita.usuario_id != usuario_id:
            raise ErrorProhibido("No tiene permiso")

        if cita.estado != EstadoCita.PENDIENTE_ACTUALIZACION:
            raise ErrorValidacion("La cita no está en proceso de edición")

        cita.estado = EstadoCita.CONFIRMADA
        await self.db.commit()
        await self.db.refresh(cita, ['servicio', 'personal', 'negocio'])
        return cita

    async def marcar_no_show(
        self,
        cita_id: UUID,
        negocio_id: UUID,
        usuario_id: UUID
    ) -> Cita:
        """
        Marca una cita como 'no_show' (cliente no se presentó).

        Solo el dueño del negocio puede realizar esta acción.
        La cita debe ser pasada (fecha_hora_fin < ahora) y estar
        en estado 'confirmada' o 'completada'.

        Args:
            cita_id: ID de la cita
            negocio_id: ID del negocio
            usuario_id: ID del usuario (debe ser dueño)

        Returns:
            Cita actualizada con estado no_show

        Raises:
            ErrorProhibido: Si el usuario no es dueño del negocio
            ErrorValidacion: Si la cita no cumple los requisitos
        """
        # Verificar que es dueño
        es_dueno = await self.verificar_es_dueno(negocio_id, usuario_id)
        if not es_dueno:
            raise ErrorProhibido("Solo el dueño del negocio puede marcar no asistió")

        cita = await self.obtener_cita(cita_id, negocio_id)

        # Verificar que la cita ya terminó
        ahora = ahora_lima()
        if cita.fecha_hora_fin >= ahora:
            raise ErrorValidacion("Solo se pueden marcar como no asistió citas que ya pasaron")

        # Verificar estado válido
        if cita.estado not in [EstadoCita.CONFIRMADA, EstadoCita.COMPLETADA]:
            raise ErrorValidacion(
                f"No se puede marcar no asistió una cita con estado '{cita.estado.value}'"
            )

        cita.estado = EstadoCita.NO_SHOW
        await self.db.commit()
        await self.db.refresh(cita, ['servicio', 'personal', 'negocio', 'feedback'])
        return cita

    async def _slot_disponible_para_edicion(
        self,
        cita_id_excluir: UUID,
        personal_id: UUID,
        fecha_hora_inicio,
        fecha_hora_fin
    ) -> bool:
        """
        Verifica disponibilidad excluyendo la cita que se está editando.

        Args:
            cita_id_excluir: ID de la cita a excluir de la verificación
            personal_id: ID del personal
            fecha_hora_inicio: Inicio del slot
            fecha_hora_fin: Fin del slot

        Returns:
            True si el slot está disponible
        """
        result = await self.db.execute(
            select(Cita)
            .where(Cita.id != cita_id_excluir)
            .where(Cita.personal_id == personal_id)
            .where(Cita.estado.in_([EstadoCita.CONFIRMADA, EstadoCita.PENDIENTE_ACTUALIZACION]))
            .where(Cita.fecha_hora_inicio < fecha_hora_fin)
            .where(Cita.fecha_hora_fin > fecha_hora_inicio)
        )
        return len(result.scalars().all()) == 0

    async def _bloquear_y_validar_slot_edicion(
        self,
        cita_id_excluir: UUID,
        personal_id: UUID,
        fecha_hora_inicio,
        fecha_hora_fin
    ) -> bool:
        """
        Bloquea y valida slot para edición, excluyendo la cita actual.
        Usa SELECT FOR UPDATE para serializar acceso.

        Args:
            cita_id_excluir: ID de la cita a excluir
            personal_id: ID del personal
            fecha_hora_inicio: Inicio del slot
            fecha_hora_fin: Fin del slot

        Returns:
            True si el slot está disponible
        """
        result = await self.db.execute(
            select(Cita)
            .where(Cita.id != cita_id_excluir)
            .where(Cita.personal_id == personal_id)
            .where(Cita.estado.in_([EstadoCita.CONFIRMADA, EstadoCita.PENDIENTE_ACTUALIZACION]))
            .where(Cita.fecha_hora_inicio < fecha_hora_fin)
            .where(Cita.fecha_hora_fin > fecha_hora_inicio)
            .with_for_update()
        )
        citas_conflicto = result.scalars().all()
        return len(citas_conflicto) == 0
