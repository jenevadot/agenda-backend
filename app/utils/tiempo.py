"""
Utilidades de manejo de tiempo y zona horaria.
Todas las operaciones usan zona horaria America/Lima (UTC-5).
"""
from datetime import datetime, time, timedelta
from typing import Dict, List
from zoneinfo import ZoneInfo

# Zona horaria de Lima, Peru (UTC-5)
ZONA_LIMA = ZoneInfo("America/Lima")


def ahora_lima() -> datetime:
    """
    Retorna la fecha y hora actual en zona horaria de Lima.

    Returns:
        Datetime actual con zona horaria America/Lima
    """
    return datetime.now(ZONA_LIMA)


def a_zona_lima(dt: datetime) -> datetime:
    """
    Convierte un datetime a zona horaria de Lima.

    Args:
        dt: Datetime a convertir (puede ser naive o aware)

    Returns:
        Datetime en zona horaria America/Lima
    """
    if dt.tzinfo is None:
        # Si es naive, asumimos que ya esta en Lima
        return dt.replace(tzinfo=ZONA_LIMA)
    return dt.astimezone(ZONA_LIMA)


def generar_slots_tiempo(
    hora_apertura: time,
    hora_cierre: time,
    duracion_servicio_min: int,
    intervalo_min: int = 30
) -> List[time]:
    """
    Genera slots de tiempo disponibles entre apertura y cierre.
    Solo incluye slots donde el servicio completo cabe antes del cierre.

    Args:
        hora_apertura: Hora de apertura del negocio
        hora_cierre: Hora de cierre del negocio
        duracion_servicio_min: Duracion del servicio en minutos
        intervalo_min: Intervalo entre slots (default 30 minutos)

    Returns:
        Lista de horas de inicio de slots disponibles
    """
    slots = []

    # Convertir a minutos desde medianoche para facilitar calculo
    apertura_min = hora_apertura.hour * 60 + hora_apertura.minute
    cierre_min = hora_cierre.hour * 60 + hora_cierre.minute

    # Iterar desde apertura hasta cierre
    slot_actual = apertura_min
    while slot_actual + duracion_servicio_min <= cierre_min:
        hora = slot_actual // 60
        minuto = slot_actual % 60
        slots.append(time(hour=hora, minute=minuto))
        slot_actual += intervalo_min

    return slots


def slots_se_solapan(
    inicio1: datetime,
    fin1: datetime,
    inicio2: datetime,
    fin2: datetime
) -> bool:
    """
    Determina si dos rangos de tiempo se solapan.

    Args:
        inicio1: Inicio del primer rango
        fin1: Fin del primer rango
        inicio2: Inicio del segundo rango
        fin2: Fin del segundo rango

    Returns:
        True si los rangos se solapan, False en caso contrario
    """
    return inicio1 < fin2 and fin1 > inicio2


def agrupar_slots_por_periodo(slots: List[time]) -> Dict[str, List[time]]:
    """
    Agrupa slots de tiempo en periodos del dia.

    Periodos:
    - manana: 06:00 - 11:59
    - mediodia: 12:00 - 15:59
    - tarde: 16:00 - 20:00

    Args:
        slots: Lista de horas a agrupar

    Returns:
        Diccionario con slots agrupados por periodo
    """
    resultado = {
        "manana": [],
        "mediodia": [],
        "tarde": []
    }

    for slot in slots:
        hora = slot.hour
        if 6 <= hora < 12:
            resultado["manana"].append(slot)
        elif 12 <= hora < 16:
            resultado["mediodia"].append(slot)
        elif 16 <= hora <= 20:
            resultado["tarde"].append(slot)

    return resultado
