"""
Utilidades comunes
"""
from app.utils.seguridad import (
    hashear_contrasena,
    verificar_contrasena,
    crear_token_acceso,
    decodificar_token_acceso,
)
from app.utils.tiempo import (
    ZONA_LIMA,
    ahora_lima,
    a_zona_lima,
    generar_slots_tiempo,
    slots_se_solapan,
    agrupar_slots_por_periodo,
)
from app.utils.codigo_confirmacion import generar_codigo_confirmacion
from app.utils.idempotencia import (
    calcular_hash_solicitud,
    limpiar_claves_idempotencia_expiradas,
)

__all__ = [
    # Seguridad
    "hashear_contrasena",
    "verificar_contrasena",
    "crear_token_acceso",
    "decodificar_token_acceso",
    # Tiempo
    "ZONA_LIMA",
    "ahora_lima",
    "a_zona_lima",
    "generar_slots_tiempo",
    "slots_se_solapan",
    "agrupar_slots_por_periodo",
    # Codigo confirmacion
    "generar_codigo_confirmacion",
    # Idempotencia
    "calcular_hash_solicitud",
    "limpiar_claves_idempotencia_expiradas",
]
