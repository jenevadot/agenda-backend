"""
Pruebas para el servicio de autenticación.
Cubre: registro de usuario, login, y obtención de usuario actual.
"""
import pytest
import pytest_asyncio
from uuid import uuid4

from app.services.auth_service import AuthService
from app.schemas.auth import UsuarioRegistrar, UsuarioLogin
from app.excepciones import ErrorConflicto, ErrorNoAutorizado


class TestRegistrarUsuario:
    """Pruebas para el registro de usuarios."""

    @pytest.mark.asyncio
    async def test_registrar_usuario_exitoso(self, db_session):
        """Verifica registro exitoso de un nuevo usuario."""
        service = AuthService(db_session)
        datos = UsuarioRegistrar(
            email="nuevo@test.com",
            contrasena="Contrasena123",
            nombre_completo="Nuevo Usuario",
            telefono="987654321"
        )

        usuario = await service.registrar_usuario(datos)

        assert usuario.id is not None
        assert usuario.email == "nuevo@test.com"
        assert usuario.nombre_completo == "Nuevo Usuario"
        assert usuario.telefono == "987654321"
        assert usuario.activo is True
        assert usuario.rol.value == "cliente"

    @pytest.mark.asyncio
    async def test_registrar_hashea_contrasena(self, db_session):
        """Verifica que la contraseña se hashea correctamente."""
        service = AuthService(db_session)
        datos = UsuarioRegistrar(
            email="hash@test.com",
            contrasena="MiContrasena123",
            nombre_completo="Test User",
            telefono="987654321"
        )

        usuario = await service.registrar_usuario(datos)

        # La contraseña no debe guardarse en texto plano
        assert usuario.contrasena_hash != "MiContrasena123"
        assert usuario.contrasena_hash.startswith("$2b$")  # bcrypt

    @pytest.mark.asyncio
    async def test_registrar_email_duplicado_falla(self, db_session):
        """Verifica que no se puede registrar email duplicado."""
        service = AuthService(db_session)
        datos = UsuarioRegistrar(
            email="duplicado@test.com",
            contrasena="Contrasena123",
            nombre_completo="Primer Usuario",
            telefono="987654321"
        )

        # Primer registro exitoso
        await service.registrar_usuario(datos)

        # Segundo registro con mismo email debe fallar
        datos2 = UsuarioRegistrar(
            email="duplicado@test.com",
            contrasena="OtraContrasena",
            nombre_completo="Segundo Usuario",
            telefono="987654322"
        )

        with pytest.raises(ErrorConflicto) as exc_info:
            await service.registrar_usuario(datos2)

        assert "email ya está registrado" in exc_info.value.mensaje


class TestAutenticarUsuario:
    """Pruebas para autenticación de usuarios."""

    @pytest.mark.asyncio
    async def test_login_exitoso(self, db_session):
        """Verifica login exitoso con credenciales válidas."""
        service = AuthService(db_session)

        # Registrar usuario primero
        registro = UsuarioRegistrar(
            email="login@test.com",
            contrasena="MiContrasena123",
            nombre_completo="Login User",
            telefono="987654321"
        )
        await service.registrar_usuario(registro)

        # Intentar login
        login = UsuarioLogin(
            email="login@test.com",
            contrasena="MiContrasena123"
        )
        resultado = await service.autenticar_usuario(login)

        assert resultado.access_token is not None
        assert len(resultado.access_token) > 0
        assert resultado.token_type == "bearer"

    @pytest.mark.asyncio
    async def test_login_email_inexistente(self, db_session):
        """Verifica que email inexistente falla correctamente."""
        service = AuthService(db_session)
        login = UsuarioLogin(
            email="noexiste@test.com",
            contrasena="Cualquiera"
        )

        with pytest.raises(ErrorNoAutorizado) as exc_info:
            await service.autenticar_usuario(login)

        assert "Credenciales inválidas" in exc_info.value.mensaje

    @pytest.mark.asyncio
    async def test_login_contrasena_incorrecta(self, db_session):
        """Verifica que contraseña incorrecta falla correctamente."""
        service = AuthService(db_session)

        # Registrar usuario
        registro = UsuarioRegistrar(
            email="wrongpass@test.com",
            contrasena="ContrasenaCorrecta",
            nombre_completo="Test User",
            telefono="987654321"
        )
        await service.registrar_usuario(registro)

        # Intentar login con contraseña incorrecta
        login = UsuarioLogin(
            email="wrongpass@test.com",
            contrasena="ContrasenaIncorrecta"
        )

        with pytest.raises(ErrorNoAutorizado) as exc_info:
            await service.autenticar_usuario(login)

        assert "Credenciales inválidas" in exc_info.value.mensaje


class TestObtenerUsuarioActual:
    """Pruebas para obtención de usuario desde token."""

    @pytest.mark.asyncio
    async def test_obtener_usuario_de_token_valido(self, db_session):
        """Verifica que se obtiene usuario de token válido."""
        service = AuthService(db_session)

        # Registrar y hacer login
        registro = UsuarioRegistrar(
            email="token@test.com",
            contrasena="Contrasena123",
            nombre_completo="Token User",
            telefono="987654321"
        )
        await service.registrar_usuario(registro)

        login = UsuarioLogin(
            email="token@test.com",
            contrasena="Contrasena123"
        )
        token_respuesta = await service.autenticar_usuario(login)

        # Obtener usuario del token
        usuario = await service.obtener_usuario_actual(token_respuesta.access_token)

        assert usuario.email == "token@test.com"
        assert usuario.rol == "cliente"

    @pytest.mark.asyncio
    async def test_token_invalido_falla(self, db_session):
        """Verifica que token inválido falla correctamente."""
        service = AuthService(db_session)

        with pytest.raises(ErrorNoAutorizado):
            await service.obtener_usuario_actual("token.invalido.aqui")

    @pytest.mark.asyncio
    async def test_token_vacio_falla(self, db_session):
        """Verifica que token vacío falla correctamente."""
        service = AuthService(db_session)

        with pytest.raises(ErrorNoAutorizado):
            await service.obtener_usuario_actual("")


class TestObtenerUsuarioPorId:
    """Pruebas para búsqueda de usuario por ID."""

    @pytest.mark.asyncio
    async def test_obtener_usuario_existente(self, db_session):
        """Verifica que se obtiene usuario por ID correcto."""
        service = AuthService(db_session)

        # Registrar usuario
        registro = UsuarioRegistrar(
            email="byid@test.com",
            contrasena="Contrasena123",
            nombre_completo="By ID User",
            telefono="987654321"
        )
        usuario_creado = await service.registrar_usuario(registro)

        # Buscar por ID
        usuario = await service.obtener_usuario_por_id(usuario_creado.id)

        assert usuario is not None
        assert usuario.email == "byid@test.com"

    @pytest.mark.asyncio
    async def test_obtener_usuario_inexistente(self, db_session):
        """Verifica que ID inexistente retorna None."""
        service = AuthService(db_session)
        id_inexistente = uuid4()

        usuario = await service.obtener_usuario_por_id(id_inexistente)

        assert usuario is None
