"""
Pruebas unitarias para funciones de seguridad.
Cubre: hasheo de contraseñas, verificación y manejo de JWT.
"""
import pytest
from jose import jwt

from app.utils.seguridad import (
    hashear_contrasena,
    verificar_contrasena,
    crear_token_acceso,
    decodificar_token_acceso
)
from app.config import configuracion


class TestHashearContrasena:
    """Pruebas para la función hashear_contrasena."""

    def test_hashear_contrasena_retorna_hash(self):
        """Verifica que hashear_contrasena retorna un hash diferente al original."""
        contrasena = "MiContrasena123"
        hash_resultado = hashear_contrasena(contrasena)

        assert hash_resultado != contrasena
        assert hash_resultado.startswith("$2b$")  # bcrypt prefix

    def test_mismo_password_diferente_hash(self):
        """Verifica que el mismo password produce hashes diferentes (por el salt)."""
        contrasena = "MiContrasena123"
        hash1 = hashear_contrasena(contrasena)
        hash2 = hashear_contrasena(contrasena)

        assert hash1 != hash2  # Salt diferente en cada llamada

    def test_hash_tiene_longitud_correcta(self):
        """Verifica que el hash tiene la longitud esperada de bcrypt."""
        contrasena = "Test123"
        hash_resultado = hashear_contrasena(contrasena)

        # bcrypt produce hashes de 60 caracteres
        assert len(hash_resultado) == 60

    def test_hashear_contrasena_vacia(self):
        """Verifica que se puede hashear una contraseña vacía."""
        hash_resultado = hashear_contrasena("")

        assert hash_resultado.startswith("$2b$")
        assert len(hash_resultado) == 60


class TestVerificarContrasena:
    """Pruebas para la función verificar_contrasena."""

    def test_contrasena_correcta_retorna_true(self):
        """Verifica que una contraseña correcta retorna True."""
        contrasena = "MiContrasena123"
        hash_guardado = hashear_contrasena(contrasena)

        assert verificar_contrasena(contrasena, hash_guardado) is True

    def test_contrasena_incorrecta_retorna_false(self):
        """Verifica que una contraseña incorrecta retorna False."""
        hash_guardado = hashear_contrasena("ContraseñaOriginal")

        assert verificar_contrasena("ContraseñaIncorrecta", hash_guardado) is False

    def test_contrasena_similar_retorna_false(self):
        """Verifica que una contraseña similar pero diferente retorna False."""
        hash_guardado = hashear_contrasena("MiContrasena123")

        assert verificar_contrasena("micontrasena123", hash_guardado) is False  # case diff
        assert verificar_contrasena("MiContrasena124", hash_guardado) is False  # 1 char diff

    def test_contrasena_vacia_vs_no_vacia(self):
        """Verifica que contraseña vacía no coincide con hash de no vacía."""
        hash_guardado = hashear_contrasena("AlgunaContrasena")

        assert verificar_contrasena("", hash_guardado) is False


class TestCrearTokenAcceso:
    """Pruebas para la función crear_token_acceso."""

    def test_token_contiene_claims(self):
        """Verifica que el token contiene los claims esperados."""
        data = {"sub": "123", "email": "test@test.com", "rol": "cliente"}
        token = crear_token_acceso(data)

        payload = jwt.decode(
            token,
            configuracion.JWT_CLAVE_SECRETA,
            algorithms=[configuracion.JWT_ALGORITMO]
        )

        assert payload["sub"] == "123"
        assert payload["email"] == "test@test.com"
        assert payload["rol"] == "cliente"
        assert "exp" in payload

    def test_token_es_string_valido(self):
        """Verifica que el token es un string con formato JWT."""
        data = {"sub": "test"}
        token = crear_token_acceso(data)

        # JWT tiene 3 partes separadas por puntos
        partes = token.split(".")
        assert len(partes) == 3

    def test_token_con_datos_vacios(self):
        """Verifica que se puede crear token con datos vacíos."""
        token = crear_token_acceso({})

        payload = jwt.decode(
            token,
            configuracion.JWT_CLAVE_SECRETA,
            algorithms=[configuracion.JWT_ALGORITMO]
        )

        assert "exp" in payload

    def test_token_tiene_expiracion(self):
        """Verifica que el token tiene fecha de expiración."""
        data = {"sub": "123"}
        token = crear_token_acceso(data)

        payload = jwt.decode(
            token,
            configuracion.JWT_CLAVE_SECRETA,
            algorithms=[configuracion.JWT_ALGORITMO]
        )

        assert "exp" in payload
        assert isinstance(payload["exp"], int)


class TestDecodificarTokenAcceso:
    """Pruebas para la función decodificar_token_acceso."""

    def test_token_valido_retorna_payload(self):
        """Verifica que un token válido retorna el payload correcto."""
        data = {"sub": "123", "email": "test@test.com"}
        token = crear_token_acceso(data)

        payload = decodificar_token_acceso(token)

        assert payload["sub"] == "123"
        assert payload["email"] == "test@test.com"

    def test_token_invalido_lanza_excepcion(self):
        """Verifica que un token inválido lanza excepción."""
        with pytest.raises(Exception):
            decodificar_token_acceso("token.invalido.aqui")

    def test_token_con_firma_incorrecta_lanza_excepcion(self):
        """Verifica que un token con firma incorrecta lanza excepción."""
        # Crear token con firma incorrecta
        token_falso = jwt.encode(
            {"sub": "123"},
            "clave-incorrecta",
            algorithm="HS256"
        )

        with pytest.raises(Exception):
            decodificar_token_acceso(token_falso)

    def test_token_malformado_lanza_excepcion(self):
        """Verifica que un token malformado lanza excepción."""
        with pytest.raises(Exception):
            decodificar_token_acceso("no-es-un-jwt")

    def test_token_vacio_lanza_excepcion(self):
        """Verifica que un token vacío lanza excepción."""
        with pytest.raises(Exception):
            decodificar_token_acceso("")
