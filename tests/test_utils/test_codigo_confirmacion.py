"""
Pruebas unitarias para el generador de código de confirmación.
"""
import pytest
import string

from app.utils.codigo_confirmacion import generar_codigo_confirmacion


class TestGenerarCodigoConfirmacion:
    """Pruebas para la función generar_codigo_confirmacion."""

    def test_longitud_default_12(self):
        """Verifica que la longitud por defecto es 12."""
        codigo = generar_codigo_confirmacion()

        assert len(codigo) == 12

    def test_longitud_personalizada(self):
        """Verifica que respeta longitud personalizada."""
        codigo_8 = generar_codigo_confirmacion(longitud=8)
        codigo_20 = generar_codigo_confirmacion(longitud=20)

        assert len(codigo_8) == 8
        assert len(codigo_20) == 20

    def test_solo_mayusculas_y_digitos(self):
        """Verifica que solo contiene mayúsculas y dígitos."""
        codigo = generar_codigo_confirmacion()
        caracteres_validos = set(string.ascii_uppercase + string.digits)

        for char in codigo:
            assert char in caracteres_validos

    def test_codigos_unicos(self):
        """Verifica que genera códigos únicos."""
        codigos = [generar_codigo_confirmacion() for _ in range(1000)]

        # Todos deben ser únicos
        assert len(set(codigos)) == 1000

    def test_no_contiene_caracteres_confusos(self):
        """Verifica formato legible (mayúsculas y números)."""
        codigo = generar_codigo_confirmacion()

        # No debe contener minúsculas
        for char in codigo:
            assert char not in string.ascii_lowercase

    def test_longitud_cero(self):
        """Verifica comportamiento con longitud cero."""
        codigo = generar_codigo_confirmacion(longitud=0)

        assert codigo == ""

    def test_longitud_uno(self):
        """Verifica que funciona con longitud mínima."""
        codigo = generar_codigo_confirmacion(longitud=1)

        assert len(codigo) == 1
        assert codigo in string.ascii_uppercase + string.digits

    def test_formato_ejemplo(self):
        """Verifica que el código tiene formato similar a A7X9B2K4M1P3."""
        codigo = generar_codigo_confirmacion()

        # Solo letras mayúsculas y números
        assert codigo.isupper() or codigo.isalnum()
        # Sin espacios ni caracteres especiales
        assert codigo.isalnum()
