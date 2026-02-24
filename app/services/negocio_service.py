"""
Servicio de negocio para operaciones CRUD de negocios/salones.
"""
from typing import List, Optional
from uuid import UUID

from slugify import slugify
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.excepciones import ErrorNoEncontrado, ErrorProhibido
from app.models.negocio import Negocio
from app.schemas.negocio import NegocioActualizar, NegocioCrear


class NegocioService:
    """Servicio para gestionar operaciones de negocios."""

    def __init__(self, db: AsyncSession):
        """
        Inicializa el servicio con una sesión de base de datos.

        Args:
            db: Sesión async de SQLAlchemy
        """
        self.db = db

    async def crear_negocio(self, datos: NegocioCrear, dueno_id: UUID) -> Negocio:
        """
        Crea un nuevo negocio.

        Args:
            datos: Datos del negocio a crear
            dueno_id: ID del usuario dueño

        Returns:
            El negocio creado
        """
        # Generar slug único
        slug = await self._generar_slug_unico(datos.nombre)

        negocio = Negocio(
            dueno_id=dueno_id,
            nombre=datos.nombre,
            slug=slug,
            direccion=datos.direccion,
            telefono=datos.telefono
        )

        self.db.add(negocio)
        await self.db.commit()
        await self.db.refresh(negocio)

        return negocio

    async def obtener_por_id(self, negocio_id: UUID) -> Negocio:
        """
        Obtiene un negocio por su ID.

        Args:
            negocio_id: ID del negocio

        Returns:
            El negocio encontrado

        Raises:
            ErrorNoEncontrado: Si el negocio no existe
        """
        result = await self.db.execute(
            select(Negocio).where(Negocio.id == negocio_id)
        )
        negocio = result.scalar_one_or_none()

        if negocio is None:
            raise ErrorNoEncontrado(
                mensaje="Negocio no encontrado",
                detalles={"negocio_id": str(negocio_id)}
            )

        return negocio

    async def obtener_por_slug(self, slug: str) -> Negocio:
        """
        Obtiene un negocio por su slug.

        Args:
            slug: Slug del negocio

        Returns:
            El negocio encontrado

        Raises:
            ErrorNoEncontrado: Si el negocio no existe
        """
        result = await self.db.execute(
            select(Negocio).where(Negocio.slug == slug)
        )
        negocio = result.scalar_one_or_none()

        if negocio is None:
            raise ErrorNoEncontrado(
                mensaje="Negocio no encontrado",
                detalles={"slug": slug}
            )

        return negocio

    async def listar_por_dueno(self, dueno_id: UUID) -> List[Negocio]:
        """
        Lista todos los negocios de un dueño.

        Args:
            dueno_id: ID del usuario dueño

        Returns:
            Lista de negocios del dueño
        """
        result = await self.db.execute(
            select(Negocio)
            .where(Negocio.dueno_id == dueno_id)
            .order_by(Negocio.creado_en.desc())
        )
        return list(result.scalars().all())

    async def listar_publicos(self) -> List[Negocio]:
        """
        Lista todos los negocios activos ordenados alfabéticamente.

        Usado para directorio público de negocios donde los clientes
        pueden descubrir salones disponibles.

        Returns:
            Lista de negocios activos ordenados por nombre
        """
        result = await self.db.execute(
            select(Negocio)
            .where(Negocio.activo == True)
            .order_by(Negocio.nombre.asc())
        )
        return list(result.scalars().all())

    async def actualizar(
        self,
        negocio_id: UUID,
        datos: NegocioActualizar,
        usuario_id: UUID
    ) -> Negocio:
        """
        Actualiza un negocio existente.

        Args:
            negocio_id: ID del negocio a actualizar
            datos: Datos a actualizar
            usuario_id: ID del usuario que realiza la actualización

        Returns:
            El negocio actualizado

        Raises:
            ErrorNoEncontrado: Si el negocio no existe
            ErrorProhibido: Si el usuario no es el dueño
        """
        negocio = await self.obtener_por_id(negocio_id)

        # Verificar que el usuario es el dueño
        if negocio.dueno_id != usuario_id:
            raise ErrorProhibido(
                mensaje="No tiene permisos para modificar este negocio",
                detalles={"negocio_id": str(negocio_id)}
            )

        # Actualizar campos proporcionados
        update_data = datos.model_dump(exclude_unset=True)

        # Si se actualiza el nombre, regenerar slug
        if "nombre" in update_data:
            update_data["slug"] = await self._generar_slug_unico(
                update_data["nombre"],
                exclude_id=negocio_id
            )

        for field, value in update_data.items():
            setattr(negocio, field, value)

        await self.db.commit()
        await self.db.refresh(negocio)

        return negocio

    async def verificar_dueno(self, negocio_id: UUID, usuario_id: UUID) -> Negocio:
        """
        Verifica que un usuario es dueño de un negocio.

        Args:
            negocio_id: ID del negocio
            usuario_id: ID del usuario

        Returns:
            El negocio si el usuario es dueño

        Raises:
            ErrorNoEncontrado: Si el negocio no existe
            ErrorProhibido: Si el usuario no es el dueño
        """
        negocio = await self.obtener_por_id(negocio_id)

        if negocio.dueno_id != usuario_id:
            raise ErrorProhibido(
                mensaje="No es dueño de este negocio",
                detalles={"negocio_id": str(negocio_id)}
            )

        return negocio

    async def _generar_slug_unico(
        self,
        nombre: str,
        exclude_id: Optional[UUID] = None
    ) -> str:
        """
        Genera un slug único a partir del nombre del negocio.

        Si el slug base ya existe, agrega un sufijo numérico.

        Args:
            nombre: Nombre del negocio
            exclude_id: ID de negocio a excluir de la búsqueda (para actualizaciones)

        Returns:
            Slug único
        """
        base_slug = slugify(nombre, max_length=80)
        slug = base_slug
        contador = 1

        while await self._slug_existe(slug, exclude_id):
            slug = f"{base_slug}-{contador}"
            contador += 1

        return slug

    async def _slug_existe(
        self,
        slug: str,
        exclude_id: Optional[UUID] = None
    ) -> bool:
        """
        Verifica si un slug ya existe en la base de datos.

        Args:
            slug: Slug a verificar
            exclude_id: ID de negocio a excluir de la búsqueda

        Returns:
            True si el slug existe, False en caso contrario
        """
        query = select(Negocio.id).where(Negocio.slug == slug)
        if exclude_id:
            query = query.where(Negocio.id != exclude_id)

        result = await self.db.execute(query)
        return result.scalar_one_or_none() is not None
