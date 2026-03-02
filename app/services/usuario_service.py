"""
Servicio de usuario.
Lógica de negocio para gestión de perfil y preferencias del usuario.
"""
from typing import Optional
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.usuario import Usuario
from app.models.preferencias_usuario import PreferenciasUsuario
from app.schemas.preferencias import PreferenciasCrear
from app.schemas.usuario import PerfilActualizar


class UsuarioService:
    """Servicio para gestión de perfil y preferencias del usuario."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def obtener_por_id(self, usuario_id: UUID) -> Usuario:
        """Obtiene un usuario por su ID."""
        result = await self.db.execute(
            select(Usuario).where(Usuario.id == usuario_id)
        )
        usuario = result.scalar_one_or_none()
        if not usuario:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Usuario no encontrado"
            )
        return usuario

    async def actualizar_perfil(
        self, usuario_id: UUID, datos: PerfilActualizar
    ) -> Usuario:
        """
        Actualiza los campos del perfil del usuario.
        Solo modifica los campos que se proveen (distintos de None).
        """
        usuario = await self.obtener_por_id(usuario_id)

        if datos.nombre_completo is not None:
            usuario.nombre_completo = datos.nombre_completo.strip()
        if datos.telefono is not None:
            usuario.telefono = datos.telefono

        await self.db.commit()
        await self.db.refresh(usuario)
        return usuario

    async def obtener_preferencias(
        self, usuario_id: UUID
    ) -> Optional[PreferenciasUsuario]:
        """Obtiene las preferencias del usuario. Retorna None si no existen."""
        result = await self.db.execute(
            select(PreferenciasUsuario).where(
                PreferenciasUsuario.usuario_id == usuario_id
            )
        )
        return result.scalar_one_or_none()

    async def upsert_preferencias(
        self, usuario_id: UUID, datos: PreferenciasCrear
    ) -> PreferenciasUsuario:
        """
        Crea o reemplaza las preferencias del usuario.
        Si ya existen, actualiza todos los campos con los nuevos valores.
        """
        preferencias = await self.obtener_preferencias(usuario_id)

        if preferencias is None:
            preferencias = PreferenciasUsuario(
                usuario_id=usuario_id,
                dias_preferentes=datos.dias_preferentes,
                negocio_id=datos.negocio_id,
                personal_id=datos.personal_id,
                comentario=datos.comentario,
            )
            self.db.add(preferencias)
        else:
            preferencias.dias_preferentes = datos.dias_preferentes
            preferencias.negocio_id = datos.negocio_id
            preferencias.personal_id = datos.personal_id
            preferencias.comentario = datos.comentario

        await self.db.commit()
        await self.db.refresh(preferencias)
        return preferencias
