"""
Servicio para operaciones CRUD de servicios de salón.
"""
from typing import List, Optional
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.excepciones import ErrorNoEncontrado, ErrorProhibido
from app.models.negocio import Negocio
from app.models.personal import Personal
from app.models.servicio import Servicio
from app.schemas.servicio import ServicioActualizar, ServicioCrear, ServiciosListado


class ServicioService:
    """Servicio para gestionar operaciones de servicios del salón."""

    def __init__(self, db: AsyncSession):
        """
        Inicializa el servicio con una sesión de base de datos.

        Args:
            db: Sesión async de SQLAlchemy
        """
        self.db = db

    async def crear_servicio(
        self,
        negocio_id: UUID,
        datos: ServicioCrear
    ) -> Servicio:
        """
        Crea un nuevo servicio para un negocio.

        Args:
            negocio_id: ID del negocio
            datos: Datos del servicio a crear

        Returns:
            El servicio creado con personal asignado
        """
        # Crear el servicio
        servicio = Servicio(
            negocio_id=negocio_id,
            nombre=datos.nombre,
            duracion_minutos=datos.duracion_minutos,
            precio_pen=datos.precio_pen
        )

        self.db.add(servicio)
        await self.db.flush()  # Para obtener el ID

        # Asignar personal si se proporcionó
        if datos.personal_ids:
            await self._asignar_personal(servicio, datos.personal_ids, negocio_id)

        await self.db.commit()

        # Recargar con relaciones
        return await self.obtener_por_id_con_personal(servicio.id)

    async def listar_servicios(
        self,
        negocio_id: UUID,
        pagina: int = 1,
        por_pagina: int = 20,
        solo_activos: bool = True
    ) -> ServiciosListado:
        """
        Lista servicios de un negocio con paginación.

        Args:
            negocio_id: ID del negocio
            pagina: Número de página (1-indexed)
            por_pagina: Items por página
            solo_activos: Si True, solo retorna servicios activos

        Returns:
            Listado paginado de servicios
        """
        # Query base
        query = (
            select(Servicio)
            .options(selectinload(Servicio.personal))
            .where(Servicio.negocio_id == negocio_id)
        )

        if solo_activos:
            query = query.where(Servicio.activo == True)

        # Contar total
        count_query = (
            select(func.count())
            .select_from(Servicio)
            .where(Servicio.negocio_id == negocio_id)
        )
        if solo_activos:
            count_query = count_query.where(Servicio.activo == True)

        total_result = await self.db.execute(count_query)
        total = total_result.scalar() or 0

        # Aplicar paginación
        offset = (pagina - 1) * por_pagina
        query = query.offset(offset).limit(por_pagina).order_by(Servicio.nombre)

        result = await self.db.execute(query)
        servicios = list(result.scalars().all())

        return ServiciosListado(
            items=servicios,
            total=total,
            pagina=pagina,
            por_pagina=por_pagina
        )

    async def obtener_por_id(self, servicio_id: UUID) -> Servicio:
        """
        Obtiene un servicio por su ID.

        Args:
            servicio_id: ID del servicio

        Returns:
            El servicio encontrado

        Raises:
            ErrorNoEncontrado: Si el servicio no existe
        """
        result = await self.db.execute(
            select(Servicio).where(Servicio.id == servicio_id)
        )
        servicio = result.scalar_one_or_none()

        if servicio is None:
            raise ErrorNoEncontrado(
                mensaje="Servicio no encontrado",
                detalles={"servicio_id": str(servicio_id)}
            )

        return servicio

    async def obtener_por_id_con_personal(self, servicio_id: UUID) -> Servicio:
        """
        Obtiene un servicio por su ID con personal cargado.

        Args:
            servicio_id: ID del servicio

        Returns:
            El servicio con personal

        Raises:
            ErrorNoEncontrado: Si el servicio no existe
        """
        result = await self.db.execute(
            select(Servicio)
            .options(selectinload(Servicio.personal))
            .where(Servicio.id == servicio_id)
        )
        servicio = result.scalar_one_or_none()

        if servicio is None:
            raise ErrorNoEncontrado(
                mensaje="Servicio no encontrado",
                detalles={"servicio_id": str(servicio_id)}
            )

        return servicio

    async def actualizar_servicio(
        self,
        servicio_id: UUID,
        datos: ServicioActualizar,
        negocio_id: UUID
    ) -> Servicio:
        """
        Actualiza un servicio existente.

        Args:
            servicio_id: ID del servicio a actualizar
            datos: Datos a actualizar
            negocio_id: ID del negocio (para verificación)

        Returns:
            El servicio actualizado

        Raises:
            ErrorNoEncontrado: Si el servicio no existe
            ErrorProhibido: Si el servicio no pertenece al negocio
        """
        servicio = await self.obtener_por_id_con_personal(servicio_id)

        # Verificar que pertenece al negocio
        if servicio.negocio_id != negocio_id:
            raise ErrorProhibido(
                mensaje="El servicio no pertenece a este negocio",
                detalles={"servicio_id": str(servicio_id)}
            )

        # Actualizar campos proporcionados
        update_data = datos.model_dump(exclude_unset=True, exclude={'personal_ids'})
        for field, value in update_data.items():
            setattr(servicio, field, value)

        # Actualizar asignación de personal si se proporcionó
        if datos.personal_ids is not None:
            # Limpiar asignaciones actuales
            servicio.personal.clear()
            await self.db.flush()

            # Asignar nuevo personal
            if datos.personal_ids:
                await self._asignar_personal(servicio, datos.personal_ids, negocio_id)

        await self.db.commit()

        return await self.obtener_por_id_con_personal(servicio_id)

    async def desactivar_servicio(self, servicio_id: UUID, negocio_id: UUID) -> None:
        """
        Desactiva un servicio (soft delete).

        Args:
            servicio_id: ID del servicio a desactivar
            negocio_id: ID del negocio (para verificación)

        Raises:
            ErrorNoEncontrado: Si el servicio no existe
            ErrorProhibido: Si el servicio no pertenece al negocio
        """
        servicio = await self.obtener_por_id(servicio_id)

        # Verificar que pertenece al negocio
        if servicio.negocio_id != negocio_id:
            raise ErrorProhibido(
                mensaje="El servicio no pertenece a este negocio",
                detalles={"servicio_id": str(servicio_id)}
            )

        servicio.activo = False
        await self.db.commit()

    async def _asignar_personal(
        self,
        servicio: Servicio,
        personal_ids: List[UUID],
        negocio_id: UUID
    ) -> None:
        """
        Asigna personal a un servicio.

        Valida que todo el personal pertenezca al mismo negocio.

        Args:
            servicio: Servicio al cual asignar personal
            personal_ids: IDs del personal a asignar
            negocio_id: ID del negocio para validación

        Raises:
            ErrorNoEncontrado: Si algún personal no existe
            ErrorProhibido: Si algún personal no pertenece al negocio
        """
        if not personal_ids:
            return

        # Obtener personal del negocio
        result = await self.db.execute(
            select(Personal)
            .where(Personal.id.in_(personal_ids))
            .where(Personal.activo == True)
        )
        personal_encontrado = list(result.scalars().all())

        # Validar que todos existan
        ids_encontrados = {p.id for p in personal_encontrado}
        ids_faltantes = set(personal_ids) - ids_encontrados
        if ids_faltantes:
            raise ErrorNoEncontrado(
                mensaje="Personal no encontrado",
                detalles={"personal_ids": [str(id) for id in ids_faltantes]}
            )

        # Validar que todos pertenezcan al mismo negocio
        for personal in personal_encontrado:
            if personal.negocio_id != negocio_id:
                raise ErrorProhibido(
                    mensaje="El personal no pertenece a este negocio",
                    detalles={"personal_id": str(personal.id)}
                )

        # Asignar
        servicio.personal.extend(personal_encontrado)
