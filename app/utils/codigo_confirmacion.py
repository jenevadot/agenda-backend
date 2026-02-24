"""
Generador de codigos de confirmacion para citas.
"""
import secrets
import string


def generar_codigo_confirmacion(longitud: int = 12) -> str:
    """
    Genera un codigo de confirmacion alfanumerico unico.

    Usa letras mayusculas y digitos para facilitar lectura.
    Ejemplo: A7X9B2K4M1P3

    Args:
        longitud: Longitud del codigo (default 12)

    Returns:
        Codigo alfanumerico de la longitud especificada
    """
    caracteres = string.ascii_uppercase + string.digits
    return ''.join(secrets.choice(caracteres) for _ in range(longitud))
