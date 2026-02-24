"""
Pruebas unitarias para funciones de tiempo.
Cubre: zona horaria Lima, generación de slots, detección de solapamiento.
"""
import pytest
from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

from app.utils.tiempo import (
    ahora_lima,
    a_zona_lima,
    generar_slots_tiempo,
    slots_se_solapan,
    agrupar_slots_por_periodo,
    ZONA_LIMA
)


class TestAhoraLima:
    """Pruebas para la función ahora_lima."""

    def test_retorna_datetime_con_zona_lima(self):
        """Verifica que retorna datetime con zona horaria Lima."""
        resultado = ahora_lima()

        assert resultado.tzinfo is not None
        assert str(resultado.tzinfo) == "America/Lima"

    def test_retorna_datetime_actual(self):
        """Verifica que retorna una fecha cercana a ahora."""
        antes = datetime.now(ZONA_LIMA)
        resultado = ahora_lima()
        despues = datetime.now(ZONA_LIMA)

        assert antes <= resultado <= despues

    def test_es_aware_datetime(self):
        """Verifica que el datetime es timezone-aware."""
        resultado = ahora_lima()

        assert resultado.tzinfo is not None


class TestAZonaLima:
    """Pruebas para la función a_zona_lima."""

    def test_convierte_utc_a_lima(self):
        """Verifica que convierte UTC a Lima correctamente."""
        utc = datetime(2026, 2, 4, 15, 0, 0, tzinfo=ZoneInfo("UTC"))
        lima = a_zona_lima(utc)

        # Lima es UTC-5, entonces 15:00 UTC = 10:00 Lima
        assert lima.hour == 10
        assert str(lima.tzinfo) == "America/Lima"

    def test_convierte_naive_asume_lima(self):
        """Verifica que datetime naive se asume como Lima."""
        naive = datetime(2026, 2, 4, 10, 30, 0)
        resultado = a_zona_lima(naive)

        assert resultado.hour == 10
        assert resultado.minute == 30
        assert str(resultado.tzinfo) == "America/Lima"

    def test_convierte_otra_zona_a_lima(self):
        """Verifica conversión desde otra zona horaria."""
        ny = datetime(2026, 2, 4, 12, 0, 0, tzinfo=ZoneInfo("America/New_York"))
        lima = a_zona_lima(ny)

        # New York en febrero es UTC-5 (igual que Lima)
        assert str(lima.tzinfo) == "America/Lima"


class TestGenerarSlotsTiempo:
    """Pruebas para la función generar_slots_tiempo."""

    def test_genera_slots_cada_30_minutos(self):
        """Verifica que genera slots correctamente con intervalo de 30 min."""
        apertura = time(9, 0)
        cierre = time(12, 0)
        duracion = 30
        intervalo = 30

        slots = generar_slots_tiempo(apertura, cierre, duracion, intervalo)

        # 9:00, 9:30, 10:00, 10:30, 11:00, 11:30 = 6 slots
        assert len(slots) == 6
        assert slots[0] == time(9, 0)
        assert slots[-1] == time(11, 30)

    def test_excluye_slots_que_no_caben(self):
        """Verifica que excluye slots donde el servicio no cabe."""
        apertura = time(9, 0)
        cierre = time(10, 0)
        duracion = 45  # Servicio de 45 min
        intervalo = 30

        slots = generar_slots_tiempo(apertura, cierre, duracion, intervalo)

        # Solo 9:00 cabe (termina 9:45), 9:30 no cabe (terminaría 10:15)
        assert len(slots) == 1
        assert slots[0] == time(9, 0)

    def test_genera_slots_con_intervalo_personalizado(self):
        """Verifica generación con intervalo diferente a 30 min."""
        apertura = time(9, 0)
        cierre = time(11, 0)
        duracion = 30
        intervalo = 15  # Cada 15 minutos

        slots = generar_slots_tiempo(apertura, cierre, duracion, intervalo)

        # 9:00, 9:15, 9:30, 9:45, 10:00, 10:15, 10:30 = 7 slots
        assert len(slots) == 7
        assert slots[1] == time(9, 15)

    def test_retorna_vacio_si_servicio_no_cabe(self):
        """Verifica que retorna lista vacía si servicio es más largo que horario."""
        apertura = time(9, 0)
        cierre = time(9, 30)
        duracion = 60  # Servicio de 60 min

        slots = generar_slots_tiempo(apertura, cierre, duracion)

        assert len(slots) == 0

    def test_genera_slots_apertura_mediodia(self):
        """Verifica generación con horario de mediodía."""
        apertura = time(12, 0)
        cierre = time(14, 0)
        duracion = 30

        slots = generar_slots_tiempo(apertura, cierre, duracion)

        assert slots[0] == time(12, 0)
        assert time(12, 0) in slots


class TestSlotsSeSolapan:
    """Pruebas para la función slots_se_solapan."""

    def test_slots_solapados_retorna_true(self):
        """Verifica que detecta solapamiento correctamente."""
        inicio1 = datetime(2026, 2, 4, 10, 0)
        fin1 = datetime(2026, 2, 4, 11, 0)
        inicio2 = datetime(2026, 2, 4, 10, 30)
        fin2 = datetime(2026, 2, 4, 11, 30)

        assert slots_se_solapan(inicio1, fin1, inicio2, fin2) is True

    def test_slots_consecutivos_no_solapan(self):
        """Verifica que slots consecutivos (sin gap) no se solapan."""
        inicio1 = datetime(2026, 2, 4, 10, 0)
        fin1 = datetime(2026, 2, 4, 11, 0)
        inicio2 = datetime(2026, 2, 4, 11, 0)  # Empieza justo cuando termina el otro
        fin2 = datetime(2026, 2, 4, 12, 0)

        assert slots_se_solapan(inicio1, fin1, inicio2, fin2) is False

    def test_slots_separados_no_solapan(self):
        """Verifica que slots separados no se solapan."""
        inicio1 = datetime(2026, 2, 4, 9, 0)
        fin1 = datetime(2026, 2, 4, 10, 0)
        inicio2 = datetime(2026, 2, 4, 11, 0)
        fin2 = datetime(2026, 2, 4, 12, 0)

        assert slots_se_solapan(inicio1, fin1, inicio2, fin2) is False

    def test_slot_contenido_en_otro(self):
        """Verifica detección cuando un slot está completamente dentro de otro."""
        inicio1 = datetime(2026, 2, 4, 9, 0)
        fin1 = datetime(2026, 2, 4, 12, 0)
        inicio2 = datetime(2026, 2, 4, 10, 0)  # Dentro del primero
        fin2 = datetime(2026, 2, 4, 11, 0)

        assert slots_se_solapan(inicio1, fin1, inicio2, fin2) is True

    def test_slots_identicos(self):
        """Verifica detección de slots idénticos."""
        inicio = datetime(2026, 2, 4, 10, 0)
        fin = datetime(2026, 2, 4, 11, 0)

        assert slots_se_solapan(inicio, fin, inicio, fin) is True


class TestAgruparSlotsPorPeriodo:
    """Pruebas para la función agrupar_slots_por_periodo."""

    def test_agrupa_correctamente(self):
        """Verifica agrupación correcta por período del día."""
        slots = [
            time(8, 0), time(10, 0),   # mañana
            time(12, 0), time(14, 0),  # mediodía
            time(16, 0), time(18, 0)   # tarde
        ]

        grupos = agrupar_slots_por_periodo(slots)

        assert len(grupos["manana"]) == 2
        assert len(grupos["mediodia"]) == 2
        assert len(grupos["tarde"]) == 2

    def test_manana_6_a_11(self):
        """Verifica que mañana incluye 6:00-11:59."""
        slots = [time(6, 0), time(11, 59), time(12, 0)]

        grupos = agrupar_slots_por_periodo(slots)

        assert time(6, 0) in grupos["manana"]
        assert time(11, 59) in grupos["manana"]
        assert time(12, 0) not in grupos["manana"]

    def test_mediodia_12_a_15(self):
        """Verifica que mediodía incluye 12:00-15:59."""
        slots = [time(11, 59), time(12, 0), time(15, 59), time(16, 0)]

        grupos = agrupar_slots_por_periodo(slots)

        assert time(12, 0) in grupos["mediodia"]
        assert time(15, 59) in grupos["mediodia"]
        assert time(16, 0) not in grupos["mediodia"]

    def test_tarde_16_a_20(self):
        """Verifica que tarde incluye 16:00-20:00."""
        slots = [time(15, 59), time(16, 0), time(20, 0), time(20, 30)]

        grupos = agrupar_slots_por_periodo(slots)

        assert time(16, 0) in grupos["tarde"]
        assert time(20, 0) in grupos["tarde"]
        # Slot fuera de rango no debería estar
        assert time(20, 30) not in grupos["tarde"]

    def test_slots_fuera_de_horario_no_incluidos(self):
        """Verifica que slots muy temprano o tarde no se incluyen."""
        slots = [time(5, 0), time(21, 0), time(23, 0)]

        grupos = agrupar_slots_por_periodo(slots)

        assert len(grupos["manana"]) == 0
        assert len(grupos["mediodia"]) == 0
        assert len(grupos["tarde"]) == 0

    def test_retorna_diccionario_vacio_sin_slots(self):
        """Verifica que retorna estructura vacía con lista vacía."""
        grupos = agrupar_slots_por_periodo([])

        assert grupos == {"manana": [], "mediodia": [], "tarde": []}
