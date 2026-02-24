"""
Servicio de autenticación.
Lógica de negocio para registro, login y validación de tokens JWT.
"""
from typing import Optional
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.excepciones import ErrorConflicto, ErrorNoAutorizado
from app.models.usuario import RolUsuario, Usuario
from app.schemas.auth import (
    LoginRespuesta,
    TokenRespuesta,
    UsuarioEnToken,
    UsuarioLogin,
    UsuarioRegistrar,
    UsuarioRespuesta,
)
from app.utils.seguridad import (
    crear_token_acceso,
    decodificar_token_acceso,
    hashear_contrasena,
    verificar_contrasena,
)


class AuthService:
    """Servicio para operaciones de autenticación de usuarios."""

    def __init__(self, db: AsyncSession):
        """
        Inicializa el servicio con una sesión de base de datos.

        Args:
            db: Sesión async de SQLAlchemy
        """
        self.db = db

    async def registrar_usuario(self, datos: UsuarioRegistrar) -> Usuario:
        """
        Registra un nuevo usuario en el sistema.

        Args:
            datos: Datos de registro del usuario

        Returns:
            Usuario creado

        Raises:
            ErrorConflicto: Si el email ya está registrado
        """
        # 1. Verificar unicidad de email
        usuario_existente = await self._obtener_usuario_por_email(datos.email)
        if usuario_existente:
            raise ErrorConflicto(
                "El email ya está registrado",
                {"email": datos.email}
            )

        # 2. Hashear contraseña con bcrypt (factor 12)
        contrasena_hash = hashear_contrasena(datos.contrasena)

        # 3. Crear usuario con rol cliente por defecto
        usuario = Usuario(
            email=datos.email,
            contrasena_hash=contrasena_hash,
            nombre_completo=datos.nombre_completo,
            telefono=datos.telefono,
            rol=RolUsuario.CLIENTE
        )

        self.db.add(usuario)
        await self.db.commit()
        await self.db.refresh(usuario)

        return usuario

    async def autenticar_usuario(self, datos: UsuarioLogin) -> LoginRespuesta:
        """
        Autentica un usuario y genera un token JWT.

        Args:
            datos: Credenciales de login (email y contraseña)

        Returns:
            LoginRespuesta con usuario y token

        Raises:
            ErrorNoAutorizado: Si las credenciales son inválidas o usuario inactivo
        """
        # 1. Buscar usuario por email
        usuario = await self._obtener_usuario_por_email(datos.email)
        if not usuario:
            raise ErrorNoAutorizado("Credenciales inválidas")

        # 2. Verificar contraseña
        if not verificar_contrasena(datos.contrasena, usuario.contrasena_hash):
            raise ErrorNoAutorizado("Credenciales inválidas")

        # 3. Verificar que el usuario está activo
        if not usuario.activo:
            raise ErrorNoAutorizado("Usuario desactivado")

        # 4. Generar token JWT con claims
        token = crear_token_acceso({
            "sub": str(usuario.id),
            "email": usuario.email,
            "rol": usuario.rol.value
        })

        return LoginRespuesta(
            usuario=UsuarioRespuesta.model_validate(usuario),
            token=token
        )

    async def obtener_usuario_actual(self, token: str) -> UsuarioEnToken:
        """
        Obtiene los datos del usuario desde un token JWT.

        Args:
            token: Token JWT a decodificar

        Returns:
            UsuarioEnToken con id, email y rol

        Raises:
            ErrorNoAutorizado: Si el token es inválido o expirado
        """
        try:
            payload = decodificar_token_acceso(token)
            return UsuarioEnToken(
                id=UUID(payload["sub"]),
                email=payload["email"],
                rol=payload["rol"]
            )
        except Exception:
            raise ErrorNoAutorizado("Token inválido o expirado")

    async def _obtener_usuario_por_email(self, email: str) -> Optional[Usuario]:
        """
        Busca un usuario por su email.

        Args:
            email: Email a buscar

        Returns:
            Usuario si existe, None en caso contrario
        """
        result = await self.db.execute(
            select(Usuario).where(Usuario.email == email)
        )
        return result.scalar_one_or_none()

    async def obtener_usuario_por_id(self, usuario_id: UUID) -> Optional[Usuario]:
        """
        Busca un usuario por su ID.

        Args:
            usuario_id: ID del usuario

        Returns:
            Usuario si existe, None en caso contrario
        """
        result = await self.db.execute(
            select(Usuario).where(Usuario.id == usuario_id)
        )
        return result.scalar_one_or_none()
