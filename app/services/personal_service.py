"""
Servicio para operaciones CRUD de personal (empleados) del salón.
"""
from typing import List, Optional
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.excepciones import ErrorConflicto, ErrorNoEncontrado, ErrorProhibido
from app.models.personal import Personal
from app.schemas.personal import PersonalActualizar, PersonalCrear


class PersonalService:
    """Servicio para gestionar operaciones de personal del salón."""

    def __init__(self, db: AsyncSession):
        """
        Inicializa el servicio con una sesión de base de datos.

        Args:
            db: Sesión async de SQLAlchemy
        """
        self.db = db

    async def crear_personal(
        self,
        negocio_id: UUID,
        datos: PersonalCrear
    ) -> Personal:
        """
        Crea un nuevo miembro del personal para un negocio.

        Args:
            negocio_id: ID del negocio
            datos: Datos del personal a crear

        Returns:
            El personal creado

        Raises:
            ErrorConflicto: Si ya existe personal con ese email en el negocio
        """
        # Verificar unicidad de email en el negocio
        existente = await self._obtener_por_email_y_negocio(negocio_id, datos.email)
        if existente:
            raise ErrorConflicto(
                mensaje="Ya existe personal con este email en el negocio",
                detalles={"email": datos.email}
            )

        personal = Personal(
            negocio_id=negocio_id,
            nombre=datos.nombre,
            email=datos.email
        )

        self.db.add(personal)
        await self.db.commit()
        await self.db.refresh(personal)

        # Recargar con relaciones
        return await self.obtener_por_id_con_servicios(personal.id)

    async def listar_personal(
        self,
        negocio_id: UUID,
        solo_activos: bool = True
    ) -> List[Personal]:
        """
        Lista el personal de un negocio.

        Args:
            negocio_id: ID del negocio
            solo_activos: Si True, solo retorna personal activo

        Returns:
            Lista de personal ordenada por nombre
        """
        query = (
            select(Personal)
            .options(selectinload(Personal.servicios))
            .where(Personal.negocio_id == negocio_id)
        )

        if solo_activos:
            query = query.where(Personal.activo == True)

        query = query.order_by(Personal.nombre)

        result = await self.db.execute(query)
        return list(result.scalars().all())

    async def obtener_por_id(self, personal_id: UUID) -> Personal:
        """
        Obtiene un miembro del personal por su ID.

        Args:
            personal_id: ID del personal

        Returns:
            El personal encontrado

        Raises:
            ErrorNoEncontrado: Si el personal no existe
        """
        result = await self.db.execute(
            select(Personal).where(Personal.id == personal_id)
        )
        personal = result.scalar_one_or_none()

        if personal is None:
            raise ErrorNoEncontrado(
                mensaje="Personal no encontrado",
                detalles={"personal_id": str(personal_id)}
            )

        return personal

    async def obtener_por_id_con_servicios(self, personal_id: UUID) -> Personal:
        """
        Obtiene un miembro del personal por su ID con servicios cargados.

        Args:
            personal_id: ID del personal

        Returns:
            El personal con servicios

        Raises:
            ErrorNoEncontrado: Si el personal no existe
        """
        result = await self.db.execute(
            select(Personal)
            .options(selectinload(Personal.servicios))
            .where(Personal.id == personal_id)
        )
        personal = result.scalar_one_or_none()

        if personal is None:
            raise ErrorNoEncontrado(
                mensaje="Personal no encontrado",
                detalles={"personal_id": str(personal_id)}
            )

        return personal

    async def actualizar_personal(
        self,
        personal_id: UUID,
        datos: PersonalActualizar,
        negocio_id: UUID
    ) -> Personal:
        """
        Actualiza un miembro del personal.

        Args:
            personal_id: ID del personal a actualizar
            datos: Datos a actualizar
            negocio_id: ID del negocio (para verificación)

        Returns:
            El personal actualizado

        Raises:
            ErrorNoEncontrado: Si el personal no existe
            ErrorProhibido: Si el personal no pertenece al negocio
            ErrorConflicto: Si el nuevo email ya existe en el negocio
        """
        personal = await self.obtener_por_id_con_servicios(personal_id)

        # Verificar que pertenece al negocio
        if personal.negocio_id != negocio_id:
            raise ErrorProhibido(
                mensaje="El personal no pertenece a este negocio",
                detalles={"personal_id": str(personal_id)}
            )

        # Si se actualiza el email, verificar unicidad
        if datos.email and datos.email != personal.email:
            existente = await self._obtener_por_email_y_negocio(negocio_id, datos.email)
            if existente:
                raise ErrorConflicto(
                    mensaje="Ya existe personal con este email en el negocio",
                    detalles={"email": datos.email}
                )

        # Actualizar campos proporcionados
        update_data = datos.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(personal, field, value)

        await self.db.commit()

        return await self.obtener_por_id_con_servicios(personal_id)

    async def desactivar_personal(
        self,
        personal_id: UUID,
        negocio_id: UUID
    ) -> None:
        """
        Desactiva un miembro del personal (soft delete).

        Args:
            personal_id: ID del personal a desactivar
            negocio_id: ID del negocio (para verificación)

        Raises:
            ErrorNoEncontrado: Si el personal no existe
            ErrorProhibido: Si el personal no pertenece al negocio
        """
        personal = await self.obtener_por_id(personal_id)

        # Verificar que pertenece al negocio
        if personal.negocio_id != negocio_id:
            raise ErrorProhibido(
                mensaje="El personal no pertenece a este negocio",
                detalles={"personal_id": str(personal_id)}
            )

        personal.activo = False
        await self.db.commit()

    async def _obtener_por_email_y_negocio(
        self,
        negocio_id: UUID,
        email: str
    ) -> Optional[Personal]:
        """
        Busca personal por email dentro de un negocio.

        Args:
            negocio_id: ID del negocio
            email: Email a buscar

        Returns:
            Personal si existe, None en caso contrario
        """
        result = await self.db.execute(
            select(Personal)
            .where(Personal.negocio_id == negocio_id)
            .where(Personal.email == email)
        )
        return result.scalar_one_or_none()
