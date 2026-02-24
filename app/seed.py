"""
Seed script for creating mock users in development.
Creates pre-configured users for testing the full workflow.
"""
import asyncio
import logging
from datetime import datetime, timedelta
from decimal import Decimal
from uuid import UUID
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import AsyncSessionLocal, engine, Base
from app.models.usuario import Usuario, RolUsuario
from app.models.negocio import Negocio
from app.models.servicio import Servicio
from app.models.personal import Personal
from app.models.cita import Cita, EstadoCita
from app.models.horario_negocio import HorarioNegocio
from app.models.servicio_personal import servicio_personal
from app.utils.seguridad import hashear_contrasena

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Mock users for development
MOCK_USERS = [
    # Clientes
    {
        "id": UUID("b1eebc99-9c0b-4ef8-bb6d-6bb9bd380a22"),
        "email": "maria.garcia@email.com",
        "contrasena": "Cliente123!",
        "nombre_completo": "María García López",
        "telefono": "987654321",
        "rol": RolUsuario.CLIENTE,
    },
    {
        "id": UUID("b2eebc99-9c0b-4ef8-bb6d-6bb9bd380a23"),
        "email": "carlos.rodriguez@email.com",
        "contrasena": "Cliente123!",
        "nombre_completo": "Carlos Rodríguez Vargas",
        "telefono": "976543210",
        "rol": RolUsuario.CLIENTE,
    },
    {
        "id": UUID("b3eebc99-9c0b-4ef8-bb6d-6bb9bd380a24"),
        "email": "ana.martinez@email.com",
        "contrasena": "Cliente123!",
        "nombre_completo": "Ana Martínez Silva",
        "telefono": "965432109",
        "rol": RolUsuario.CLIENTE,
    },
    {
        "id": UUID("b4eebc99-9c0b-4ef8-bb6d-6bb9bd380a25"),
        "email": "luis.fernandez@email.com",
        "contrasena": "Cliente123!",
        "nombre_completo": "Luis Fernández Castro",
        "telefono": "954321098",
        "rol": RolUsuario.CLIENTE,
    },
    # Dueños de negocio
    {
        "id": UUID("a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11"),
        "email": "juan.perez@barberia.com",
        "contrasena": "Admin123!",
        "nombre_completo": "Juan Pérez García",
        "telefono": "999888777",
        "rol": RolUsuario.DUENO_NEGOCIO,
    },
    {
        "id": UUID("a1eebc99-9c0b-4ef8-bb6d-6bb9bd380a12"),
        "email": "nicolas.barber@email.com",
        "contrasena": "Admin123!",
        "nombre_completo": "Nicolás Rojas Paredes",
        "telefono": "988776655",
        "rol": RolUsuario.DUENO_NEGOCIO,
    },
]

# Mock businesses
MOCK_NEGOCIOS = [
    {
        "id": UUID("c2eebc99-9c0b-4ef8-bb6d-6bb9bd380a33"),
        "dueno_id": UUID("a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11"),
        "nombre": "Barbería El Corte Perfecto",
        "slug": "el-corte-perfecto",
        "activo": True,
    },
    {
        "id": UUID("c3eebc99-9c0b-4ef8-bb6d-6bb9bd380a34"),
        "dueno_id": UUID("a1eebc99-9c0b-4ef8-bb6d-6bb9bd380a12"),
        "nombre": "Nico Barber",
        "slug": "nico-barber",
        "activo": True,
    },
]

# Mock services
MOCK_SERVICIOS = [
    # Servicios de "El Corte Perfecto"
    {
        "id": UUID("f5eebc99-9c0b-4ef8-bb6d-6bb9bd380a66"),
        "negocio_id": UUID("c2eebc99-9c0b-4ef8-bb6d-6bb9bd380a33"),
        "nombre": "Corte de Mujer",
        "duracion_minutos": 45,
        "precio_pen": Decimal("35.00"),
        "activo": True,
    },
    {
        "id": UUID("f6eebc99-9c0b-4ef8-bb6d-6bb9bd380a77"),
        "negocio_id": UUID("c2eebc99-9c0b-4ef8-bb6d-6bb9bd380a33"),
        "nombre": "Corte de Hombre",
        "duracion_minutos": 30,
        "precio_pen": Decimal("25.00"),
        "activo": True,
    },
    {
        "id": UUID("f7eebc99-9c0b-4ef8-bb6d-6bb9bd380a88"),
        "negocio_id": UUID("c2eebc99-9c0b-4ef8-bb6d-6bb9bd380a33"),
        "nombre": "Corte de Niño",
        "duracion_minutos": 20,
        "precio_pen": Decimal("15.00"),
        "activo": True,
    },
    # Servicios de "Nico Barber"
    {
        "id": UUID("f8eebc99-9c0b-4ef8-bb6d-6bb9bd380a89"),
        "negocio_id": UUID("c3eebc99-9c0b-4ef8-bb6d-6bb9bd380a34"),
        "nombre": "Corte de Mujer",
        "duracion_minutos": 45,
        "precio_pen": Decimal("40.00"),
        "activo": True,
    },
    {
        "id": UUID("f9eebc99-9c0b-4ef8-bb6d-6bb9bd380a90"),
        "negocio_id": UUID("c3eebc99-9c0b-4ef8-bb6d-6bb9bd380a34"),
        "nombre": "Corte de Hombre",
        "duracion_minutos": 30,
        "precio_pen": Decimal("30.00"),
        "activo": True,
    },
    {
        "id": UUID("faeebc99-9c0b-4ef8-bb6d-6bb9bd380a91"),
        "negocio_id": UUID("c3eebc99-9c0b-4ef8-bb6d-6bb9bd380a34"),
        "nombre": "Corte de Niño",
        "duracion_minutos": 20,
        "precio_pen": Decimal("18.00"),
        "activo": True,
    },
]

# Mock staff
MOCK_PERSONAL = [
    # Personal de "El Corte Perfecto" (2 barberos)
    {
        "id": UUID("d3eebc99-9c0b-4ef8-bb6d-6bb9bd380a44"),
        "negocio_id": UUID("c2eebc99-9c0b-4ef8-bb6d-6bb9bd380a33"),
        "nombre": "Carlos Mendoza",
        "email": "carlos.mendoza@barberia.com",
        "activo": True,
    },
    {
        "id": UUID("e4eebc99-9c0b-4ef8-bb6d-6bb9bd380a55"),
        "negocio_id": UUID("c2eebc99-9c0b-4ef8-bb6d-6bb9bd380a33"),
        "nombre": "Miguel Torres",
        "email": "miguel.torres@barberia.com",
        "activo": True,
    },
    # Personal de "Nico Barber" (4 barberos)
    {
        "id": UUID("d4eebc99-9c0b-4ef8-bb6d-6bb9bd380a45"),
        "negocio_id": UUID("c3eebc99-9c0b-4ef8-bb6d-6bb9bd380a34"),
        "nombre": "Ricardo Salazar",
        "email": "ricardo.salazar@nicobarber.com",
        "activo": True,
    },
    {
        "id": UUID("d5eebc99-9c0b-4ef8-bb6d-6bb9bd380a46"),
        "negocio_id": UUID("c3eebc99-9c0b-4ef8-bb6d-6bb9bd380a34"),
        "nombre": "Andrés Campos",
        "email": "andres.campos@nicobarber.com",
        "activo": True,
    },
    {
        "id": UUID("d6eebc99-9c0b-4ef8-bb6d-6bb9bd380a47"),
        "negocio_id": UUID("c3eebc99-9c0b-4ef8-bb6d-6bb9bd380a34"),
        "nombre": "Diego Romero",
        "email": "diego.romero@nicobarber.com",
        "activo": True,
    },
    {
        "id": UUID("d7eebc99-9c0b-4ef8-bb6d-6bb9bd380a48"),
        "negocio_id": UUID("c3eebc99-9c0b-4ef8-bb6d-6bb9bd380a34"),
        "nombre": "Pablo Vega",
        "email": "pablo.vega@nicobarber.com",
        "activo": True,
    },
]

# Staff to service assignments
MOCK_ASIGNACIONES = [
    # "El Corte Perfecto" - Carlos Mendoza
    {"personal_id": UUID("d3eebc99-9c0b-4ef8-bb6d-6bb9bd380a44"), "servicio_id": UUID("f5eebc99-9c0b-4ef8-bb6d-6bb9bd380a66")},  # Corte Mujer
    {"personal_id": UUID("d3eebc99-9c0b-4ef8-bb6d-6bb9bd380a44"), "servicio_id": UUID("f6eebc99-9c0b-4ef8-bb6d-6bb9bd380a77")},  # Corte Hombre
    {"personal_id": UUID("d3eebc99-9c0b-4ef8-bb6d-6bb9bd380a44"), "servicio_id": UUID("f7eebc99-9c0b-4ef8-bb6d-6bb9bd380a88")},  # Corte Niño
    # "El Corte Perfecto" - Miguel Torres
    {"personal_id": UUID("e4eebc99-9c0b-4ef8-bb6d-6bb9bd380a55"), "servicio_id": UUID("f5eebc99-9c0b-4ef8-bb6d-6bb9bd380a66")},  # Corte Mujer
    {"personal_id": UUID("e4eebc99-9c0b-4ef8-bb6d-6bb9bd380a55"), "servicio_id": UUID("f6eebc99-9c0b-4ef8-bb6d-6bb9bd380a77")},  # Corte Hombre
    {"personal_id": UUID("e4eebc99-9c0b-4ef8-bb6d-6bb9bd380a55"), "servicio_id": UUID("f7eebc99-9c0b-4ef8-bb6d-6bb9bd380a88")},  # Corte Niño
    # "Nico Barber" - Ricardo Salazar
    {"personal_id": UUID("d4eebc99-9c0b-4ef8-bb6d-6bb9bd380a45"), "servicio_id": UUID("f8eebc99-9c0b-4ef8-bb6d-6bb9bd380a89")},  # Corte Mujer
    {"personal_id": UUID("d4eebc99-9c0b-4ef8-bb6d-6bb9bd380a45"), "servicio_id": UUID("f9eebc99-9c0b-4ef8-bb6d-6bb9bd380a90")},  # Corte Hombre
    {"personal_id": UUID("d4eebc99-9c0b-4ef8-bb6d-6bb9bd380a45"), "servicio_id": UUID("faeebc99-9c0b-4ef8-bb6d-6bb9bd380a91")},  # Corte Niño
    # "Nico Barber" - Andrés Campos
    {"personal_id": UUID("d5eebc99-9c0b-4ef8-bb6d-6bb9bd380a46"), "servicio_id": UUID("f8eebc99-9c0b-4ef8-bb6d-6bb9bd380a89")},  # Corte Mujer
    {"personal_id": UUID("d5eebc99-9c0b-4ef8-bb6d-6bb9bd380a46"), "servicio_id": UUID("f9eebc99-9c0b-4ef8-bb6d-6bb9bd380a90")},  # Corte Hombre
    {"personal_id": UUID("d5eebc99-9c0b-4ef8-bb6d-6bb9bd380a46"), "servicio_id": UUID("faeebc99-9c0b-4ef8-bb6d-6bb9bd380a91")},  # Corte Niño
    # "Nico Barber" - Diego Romero
    {"personal_id": UUID("d6eebc99-9c0b-4ef8-bb6d-6bb9bd380a47"), "servicio_id": UUID("f8eebc99-9c0b-4ef8-bb6d-6bb9bd380a89")},  # Corte Mujer
    {"personal_id": UUID("d6eebc99-9c0b-4ef8-bb6d-6bb9bd380a47"), "servicio_id": UUID("f9eebc99-9c0b-4ef8-bb6d-6bb9bd380a90")},  # Corte Hombre
    {"personal_id": UUID("d6eebc99-9c0b-4ef8-bb6d-6bb9bd380a47"), "servicio_id": UUID("faeebc99-9c0b-4ef8-bb6d-6bb9bd380a91")},  # Corte Niño
    # "Nico Barber" - Pablo Vega
    {"personal_id": UUID("d7eebc99-9c0b-4ef8-bb6d-6bb9bd380a48"), "servicio_id": UUID("f8eebc99-9c0b-4ef8-bb6d-6bb9bd380a89")},  # Corte Mujer
    {"personal_id": UUID("d7eebc99-9c0b-4ef8-bb6d-6bb9bd380a48"), "servicio_id": UUID("f9eebc99-9c0b-4ef8-bb6d-6bb9bd380a90")},  # Corte Hombre
    {"personal_id": UUID("d7eebc99-9c0b-4ef8-bb6d-6bb9bd380a48"), "servicio_id": UUID("faeebc99-9c0b-4ef8-bb6d-6bb9bd380a91")},  # Corte Niño
]

# Horarios de los negocios
MOCK_HORARIOS = [
    # "El Corte Perfecto" - Lunes a Viernes: 09:00-19:00, Sábado: 09:00-14:00
    {"negocio_id": UUID("c2eebc99-9c0b-4ef8-bb6d-6bb9bd380a33"), "dia_semana": 1, "hora_apertura": "09:00", "hora_cierre": "19:00"},
    {"negocio_id": UUID("c2eebc99-9c0b-4ef8-bb6d-6bb9bd380a33"), "dia_semana": 2, "hora_apertura": "09:00", "hora_cierre": "19:00"},
    {"negocio_id": UUID("c2eebc99-9c0b-4ef8-bb6d-6bb9bd380a33"), "dia_semana": 3, "hora_apertura": "09:00", "hora_cierre": "19:00"},
    {"negocio_id": UUID("c2eebc99-9c0b-4ef8-bb6d-6bb9bd380a33"), "dia_semana": 4, "hora_apertura": "09:00", "hora_cierre": "19:00"},
    {"negocio_id": UUID("c2eebc99-9c0b-4ef8-bb6d-6bb9bd380a33"), "dia_semana": 5, "hora_apertura": "09:00", "hora_cierre": "19:00"},
    {"negocio_id": UUID("c2eebc99-9c0b-4ef8-bb6d-6bb9bd380a33"), "dia_semana": 6, "hora_apertura": "09:00", "hora_cierre": "14:00"},
    # "Nico Barber" - Lunes a Viernes: 10:00-20:00, Sábado: 09:00-18:00
    {"negocio_id": UUID("c3eebc99-9c0b-4ef8-bb6d-6bb9bd380a34"), "dia_semana": 1, "hora_apertura": "10:00", "hora_cierre": "20:00"},
    {"negocio_id": UUID("c3eebc99-9c0b-4ef8-bb6d-6bb9bd380a34"), "dia_semana": 2, "hora_apertura": "10:00", "hora_cierre": "20:00"},
    {"negocio_id": UUID("c3eebc99-9c0b-4ef8-bb6d-6bb9bd380a34"), "dia_semana": 3, "hora_apertura": "10:00", "hora_cierre": "20:00"},
    {"negocio_id": UUID("c3eebc99-9c0b-4ef8-bb6d-6bb9bd380a34"), "dia_semana": 4, "hora_apertura": "10:00", "hora_cierre": "20:00"},
    {"negocio_id": UUID("c3eebc99-9c0b-4ef8-bb6d-6bb9bd380a34"), "dia_semana": 5, "hora_apertura": "10:00", "hora_cierre": "20:00"},
    {"negocio_id": UUID("c3eebc99-9c0b-4ef8-bb6d-6bb9bd380a34"), "dia_semana": 6, "hora_apertura": "09:00", "hora_cierre": "18:00"},
]


def generar_numero_confirmacion() -> str:
    """Generate a unique confirmation number."""
    import random
    import string
    chars = string.ascii_uppercase + string.digits
    return ''.join(random.choice(chars) for _ in range(12))


def get_citas_mock() -> list:
    """Generate mock appointments dynamically based on current date."""
    lima_tz = ZoneInfo("America/Lima")
    hoy = datetime.now(lima_tz).replace(hour=0, minute=0, second=0, microsecond=0)

    citas = [
        # ==============================================
        # PASADAS - Citas completadas (DÍA -7 a DÍA -1)
        # ==============================================
        # DÍA -7: Cita completada
        {
            "id": UUID("a0b0c0d0-e5f6-7890-abcd-ef1234567800"),
            "negocio_id": UUID("c2eebc99-9c0b-4ef8-bb6d-6bb9bd380a33"),
            "usuario_id": UUID("b1eebc99-9c0b-4ef8-bb6d-6bb9bd380a22"),
            "servicio_id": UUID("f5eebc99-9c0b-4ef8-bb6d-6bb9bd380a66"),
            "personal_id": UUID("d3eebc99-9c0b-4ef8-bb6d-6bb9bd380a44"),
            "fecha_hora_inicio": hoy - timedelta(days=7, hours=-14),
            "fecha_hora_fin": hoy - timedelta(days=7, hours=-14, minutes=-45),
            "cliente_nombre": "María García López",
            "cliente_email": "maria.garcia@email.com",
            "cliente_telefono": "987654321",
            "estado": EstadoCita.COMPLETADA,
            "numero_confirmacion": "COMP-001-24",
        },
        # DÍA -5: Cita completada
        {
            "id": UUID("a0b0c0d0-e5f6-7890-abcd-ef1234567801"),
            "negocio_id": UUID("c3eebc99-9c0b-4ef8-bb6d-6bb9bd380a34"),
            "usuario_id": UUID("b2eebc99-9c0b-4ef8-bb6d-6bb9bd380a23"),
            "servicio_id": UUID("f9eebc99-9c0b-4ef8-bb6d-6bb9bd380a90"),
            "personal_id": UUID("d4eebc99-9c0b-4ef8-bb6d-6bb9bd380a45"),
            "fecha_hora_inicio": hoy - timedelta(days=5, hours=-11),
            "fecha_hora_fin": hoy - timedelta(days=5, hours=-11, minutes=-30),
            "cliente_nombre": "Carlos Rodríguez Vargas",
            "cliente_email": "carlos.rodriguez@email.com",
            "cliente_telefono": "976543210",
            "estado": EstadoCita.COMPLETADA,
            "numero_confirmacion": "COMP-002-24",
        },
        # DÍA -3: Cita cancelada (cliente canceló)
        {
            "id": UUID("a0b0c0d0-e5f6-7890-abcd-ef1234567802"),
            "negocio_id": UUID("c3eebc99-9c0b-4ef8-bb6d-6bb9bd380a34"),
            "usuario_id": UUID("b3eebc99-9c0b-4ef8-bb6d-6bb9bd380a24"),
            "servicio_id": UUID("f8eebc99-9c0b-4ef8-bb6d-6bb9bd380a89"),
            "personal_id": UUID("d5eebc99-9c0b-4ef8-bb6d-6bb9bd380a46"),
            "fecha_hora_inicio": hoy - timedelta(days=3, hours=-16),
            "fecha_hora_fin": hoy - timedelta(days=3, hours=-16, minutes=-45),
            "cliente_nombre": "Ana Martínez Silva",
            "cliente_email": "ana.martinez@email.com",
            "cliente_telefono": "965432109",
            "estado": EstadoCita.CANCELADA,
            "numero_confirmacion": "CANC-001-24",
        },
        # DÍA -2: Cita completada
        {
            "id": UUID("a0b0c0d0-e5f6-7890-abcd-ef1234567803"),
            "negocio_id": UUID("c2eebc99-9c0b-4ef8-bb6d-6bb9bd380a33"),
            "usuario_id": UUID("b4eebc99-9c0b-4ef8-bb6d-6bb9bd380a25"),
            "servicio_id": UUID("f6eebc99-9c0b-4ef8-bb6d-6bb9bd380a77"),
            "personal_id": UUID("e4eebc99-9c0b-4ef8-bb6d-6bb9bd380a55"),
            "fecha_hora_inicio": hoy - timedelta(days=2, hours=-10),
            "fecha_hora_fin": hoy - timedelta(days=2, hours=-10, minutes=-30),
            "cliente_nombre": "Luis Fernández Castro",
            "cliente_email": "luis.fernandez@email.com",
            "cliente_telefono": "954321098",
            "estado": EstadoCita.COMPLETADA,
            "numero_confirmacion": "COMP-003-24",
        },

        # ==============================================
        # FUTURAS - Citas próximas
        # ==============================================
        # Cita para "El Corte Perfecto" - mañana a las 10:00 (CONFIRMADA)
        {
            "id": UUID("a1b2c3d4-e5f6-7890-abcd-ef1234567890"),
            "negocio_id": UUID("c2eebc99-9c0b-4ef8-bb6d-6bb9bd380a33"),
            "usuario_id": UUID("b1eebc99-9c0b-4ef8-bb6d-6bb9bd380a22"),
            "servicio_id": UUID("f6eebc99-9c0b-4ef8-bb6d-6bb9bd380a77"),
            "personal_id": UUID("d3eebc99-9c0b-4ef8-bb6d-6bb9bd380a44"),
            "fecha_hora_inicio": hoy + timedelta(days=1, hours=10),
            "fecha_hora_fin": hoy + timedelta(days=1, hours=10, minutes=30),
            "cliente_nombre": "María García López",
            "cliente_email": "maria.garcia@email.com",
            "cliente_telefono": "987654321",
            "estado": EstadoCita.CONFIRMADA,
            "numero_confirmacion": "CONF-001-24",
        },
        # DÍA +2: Cita PENDIENTE (recién creada)
        {
            "id": UUID("a0b0c0d0-e5f6-7890-abcd-ef1234567804"),
            "negocio_id": UUID("c3eebc99-9c0b-4ef8-bb6d-6bb9bd380a34"),
            "usuario_id": UUID("b2eebc99-9c0b-4ef8-bb6d-6bb9bd380a23"),
            "servicio_id": UUID("faeebc99-9c0b-4ef8-bb6d-6bb9bd380a91"),
            "personal_id": UUID("d6eebc99-9c0b-4ef8-bb6d-6bb9bd380a47"),
            "fecha_hora_inicio": hoy + timedelta(days=2, hours=9),
            "fecha_hora_fin": hoy + timedelta(days=2, hours=9, minutes=20),
            "cliente_nombre": "Carlos Rodríguez Vargas",
            "cliente_email": "carlos.rodriguez@email.com",
            "cliente_telefono": "976543210",
            "estado": EstadoCita.PENDIENTE,
            "numero_confirmacion": "PEND-001-24",
        },
        # DÍA +3: Cita PENDIENTE_ACTUALIZACION (en proceso de edición)
        {
            "id": UUID("a0b0c0d0-e5f6-7890-abcd-ef1234567805"),
            "negocio_id": UUID("c3eebc99-9c0b-4ef8-bb6d-6bb9bd380a34"),
            "usuario_id": UUID("b3eebc99-9c0b-4ef8-bb6d-6bb9bd380a24"),
            "servicio_id": UUID("f8eebc99-9c0b-4ef8-bb6d-6bb9bd380a89"),
            "personal_id": UUID("d7eebc99-9c0b-4ef8-bb6d-6bb9bd380a48"),
            "fecha_hora_inicio": hoy + timedelta(days=3, hours=15),
            "fecha_hora_fin": hoy + timedelta(days=3, hours=15, minutes=45),
            "cliente_nombre": "Ana Martínez Silva",
            "cliente_email": "ana.martinez@email.com",
            "cliente_telefono": "965432109",
            "estado": EstadoCita.PENDIENTE_ACTUALIZACION,
            "numero_confirmacion": "PUPD-001-24",
        },
        # HOY - Cita 1: 11:00
        {
            "id": UUID("a2b2c3d4-e5f6-7890-abcd-ef1234567891"),
            "negocio_id": UUID("c3eebc99-9c0b-4ef8-bb6d-6bb9bd380a34"),
            "usuario_id": UUID("b2eebc99-9c0b-4ef8-bb6d-6bb9bd380a23"),
            "servicio_id": UUID("f9eebc99-9c0b-4ef8-bb6d-6bb9bd380a90"),
            "personal_id": UUID("d4eebc99-9c0b-4ef8-bb6d-6bb9bd380a45"),
            "fecha_hora_inicio": hoy + timedelta(hours=11),
            "fecha_hora_fin": hoy + timedelta(hours=11, minutes=30),
            "cliente_nombre": "Carlos Rodríguez Vargas",
            "cliente_email": "carlos.rodriguez@email.com",
            "cliente_telefono": "976543210",
            "estado": EstadoCita.CONFIRMADA,
            "numero_confirmacion": "NICO-001-24",
        },
        # HOY - Cita 2: 15:30
        {
            "id": UUID("a3b2c3d4-e5f6-7890-abcd-ef1234567892"),
            "negocio_id": UUID("c3eebc99-9c0b-4ef8-bb6d-6bb9bd380a34"),
            "usuario_id": UUID("b3eebc99-9c0b-4ef8-bb6d-6bb9bd380a24"),
            "servicio_id": UUID("f8eebc99-9c0b-4ef8-bb6d-6bb9bd380a89"),
            "personal_id": UUID("d5eebc99-9c0b-4ef8-bb6d-6bb9bd380a46"),
            "fecha_hora_inicio": hoy + timedelta(hours=15, minutes=30),
            "fecha_hora_fin": hoy + timedelta(hours=16, minutes=15),
            "cliente_nombre": "Ana Martínez Silva",
            "cliente_email": "ana.martinez@email.com",
            "cliente_telefono": "965432109",
            "estado": EstadoCita.CONFIRMADA,
            "numero_confirmacion": "NICO-002-24",
        },
        # DÍA +1 - Cita 3: 10:00
        {
            "id": UUID("a4b2c3d4-e5f6-7890-abcd-ef1234567893"),
            "negocio_id": UUID("c3eebc99-9c0b-4ef8-bb6d-6bb9bd380a34"),
            "usuario_id": UUID("b4eebc99-9c0b-4ef8-bb6d-6bb9bd380a25"),
            "servicio_id": UUID("faeebc99-9c0b-4ef8-bb6d-6bb9bd380a91"),
            "personal_id": UUID("d6eebc99-9c0b-4ef8-bb6d-6bb9bd380a47"),
            "fecha_hora_inicio": hoy + timedelta(days=1, hours=10),
            "fecha_hora_fin": hoy + timedelta(days=1, hours=10, minutes=20),
            "cliente_nombre": "Luis Fernández Castro",
            "cliente_email": "luis.fernandez@email.com",
            "cliente_telefono": "954321098",
            "estado": EstadoCita.CONFIRMADA,
            "numero_confirmacion": "NICO-003-24",
        },
        # DÍA +1 - Cita 4: 17:00
        {
            "id": UUID("a5b2c3d4-e5f6-7890-abcd-ef1234567894"),
            "negocio_id": UUID("c3eebc99-9c0b-4ef8-bb6d-6bb9bd380a34"),
            "usuario_id": UUID("b1eebc99-9c0b-4ef8-bb6d-6bb9bd380a22"),
            "servicio_id": UUID("f9eebc99-9c0b-4ef8-bb6d-6bb9bd380a90"),
            "personal_id": UUID("d7eebc99-9c0b-4ef8-bb6d-6bb9bd380a48"),
            "fecha_hora_inicio": hoy + timedelta(days=1, hours=17),
            "fecha_hora_fin": hoy + timedelta(days=1, hours=17, minutes=30),
            "cliente_nombre": "María García López",
            "cliente_email": "maria.garcia@email.com",
            "cliente_telefono": "987654321",
            "estado": EstadoCita.CONFIRMADA,
            "numero_confirmacion": "NICO-004-24",
        },
        # DÍA +2 - Cita 5: 12:00
        {
            "id": UUID("a6b2c3d4-e5f6-7890-abcd-ef1234567895"),
            "negocio_id": UUID("c3eebc99-9c0b-4ef8-bb6d-6bb9bd380a34"),
            "usuario_id": UUID("b2eebc99-9c0b-4ef8-bb6d-6bb9bd380a23"),
            "servicio_id": UUID("f8eebc99-9c0b-4ef8-bb6d-6bb9bd380a89"),
            "personal_id": UUID("d4eebc99-9c0b-4ef8-bb6d-6bb9bd380a45"),
            "fecha_hora_inicio": hoy + timedelta(days=2, hours=12),
            "fecha_hora_fin": hoy + timedelta(days=2, hours=12, minutes=45),
            "cliente_nombre": "Carlos Rodríguez Vargas",
            "cliente_email": "carlos.rodriguez@email.com",
            "cliente_telefono": "976543210",
            "estado": EstadoCita.CONFIRMADA,
            "numero_confirmacion": "NICO-005-24",
        },
        # DÍA +2 - Cita 6: 16:00
        {
            "id": UUID("a7b2c3d4-e5f6-7890-abcd-ef1234567896"),
            "negocio_id": UUID("c3eebc99-9c0b-4ef8-bb6d-6bb9bd380a34"),
            "usuario_id": UUID("b3eebc99-9c0b-4ef8-bb6d-6bb9bd380a24"),
            "servicio_id": UUID("faeebc99-9c0b-4ef8-bb6d-6bb9bd380a91"),
            "personal_id": UUID("d5eebc99-9c0b-4ef8-bb6d-6bb9bd380a46"),
            "fecha_hora_inicio": hoy + timedelta(days=2, hours=16),
            "fecha_hora_fin": hoy + timedelta(days=2, hours=16, minutes=20),
            "cliente_nombre": "Ana Martínez Silva",
            "cliente_email": "ana.martinez@email.com",
            "cliente_telefono": "965432109",
            "estado": EstadoCita.CONFIRMADA,
            "numero_confirmacion": "NICO-006-24",
        },
        # DÍA +3 - Cita 7: 11:30
        {
            "id": UUID("a8b2c3d4-e5f6-7890-abcd-ef1234567897"),
            "negocio_id": UUID("c3eebc99-9c0b-4ef8-bb6d-6bb9bd380a34"),
            "usuario_id": UUID("b4eebc99-9c0b-4ef8-bb6d-6bb9bd380a25"),
            "servicio_id": UUID("f9eebc99-9c0b-4ef8-bb6d-6bb9bd380a90"),
            "personal_id": UUID("d6eebc99-9c0b-4ef8-bb6d-6bb9bd380a47"),
            "fecha_hora_inicio": hoy + timedelta(days=3, hours=11, minutes=30),
            "fecha_hora_fin": hoy + timedelta(days=3, hours=12),
            "cliente_nombre": "Luis Fernández Castro",
            "cliente_email": "luis.fernandez@email.com",
            "cliente_telefono": "954321098",
            "estado": EstadoCita.CONFIRMADA,
            "numero_confirmacion": "NICO-007-24",
        },
        # DÍA +3 - Cita 8: 18:00
        {
            "id": UUID("a9b2c3d4-e5f6-7890-abcd-ef1234567898"),
            "negocio_id": UUID("c3eebc99-9c0b-4ef8-bb6d-6bb9bd380a34"),
            "usuario_id": UUID("b1eebc99-9c0b-4ef8-bb6d-6bb9bd380a22"),
            "servicio_id": UUID("f8eebc99-9c0b-4ef8-bb6d-6bb9bd380a89"),
            "personal_id": UUID("d7eebc99-9c0b-4ef8-bb6d-6bb9bd380a48"),
            "fecha_hora_inicio": hoy + timedelta(days=3, hours=18),
            "fecha_hora_fin": hoy + timedelta(days=3, hours=18, minutes=45),
            "cliente_nombre": "María García López",
            "cliente_email": "maria.garcia@email.com",
            "cliente_telefono": "987654321",
            "estado": EstadoCita.CONFIRMADA,
            "numero_confirmacion": "NICO-008-24",
        },
        # DÍA +4 - Cita 9: 10:30
        {
            "id": UUID("aab2c3d4-e5f6-7890-abcd-ef1234567899"),
            "negocio_id": UUID("c3eebc99-9c0b-4ef8-bb6d-6bb9bd380a34"),
            "usuario_id": UUID("b2eebc99-9c0b-4ef8-bb6d-6bb9bd380a23"),
            "servicio_id": UUID("faeebc99-9c0b-4ef8-bb6d-6bb9bd380a91"),
            "personal_id": UUID("d4eebc99-9c0b-4ef8-bb6d-6bb9bd380a45"),
            "fecha_hora_inicio": hoy + timedelta(days=4, hours=10, minutes=30),
            "fecha_hora_fin": hoy + timedelta(days=4, hours=10, minutes=50),
            "cliente_nombre": "Carlos Rodríguez Vargas",
            "cliente_email": "carlos.rodriguez@email.com",
            "cliente_telefono": "976543210",
            "estado": EstadoCita.CONFIRMADA,
            "numero_confirmacion": "NICO-009-24",
        },
        # DÍA +4 - Cita 10: 14:00
        {
            "id": UUID("abb2c3d4-e5f6-7890-abcd-ef1234567900"),
            "negocio_id": UUID("c3eebc99-9c0b-4ef8-bb6d-6bb9bd380a34"),
            "usuario_id": UUID("b3eebc99-9c0b-4ef8-bb6d-6bb9bd380a24"),
            "servicio_id": UUID("f9eebc99-9c0b-4ef8-bb6d-6bb9bd380a90"),
            "personal_id": UUID("d5eebc99-9c0b-4ef8-bb6d-6bb9bd380a46"),
            "fecha_hora_inicio": hoy + timedelta(days=4, hours=14),
            "fecha_hora_fin": hoy + timedelta(days=4, hours=14, minutes=30),
            "cliente_nombre": "Ana Martínez Silva",
            "cliente_email": "ana.martinez@email.com",
            "cliente_telefono": "965432109",
            "estado": EstadoCita.CONFIRMADA,
            "numero_confirmacion": "NICO-010-24",
        },
        # DÍA +5 - Cita 11: 13:00
        {
            "id": UUID("acb2c3d4-e5f6-7890-abcd-ef1234567901"),
            "negocio_id": UUID("c3eebc99-9c0b-4ef8-bb6d-6bb9bd380a34"),
            "usuario_id": UUID("b4eebc99-9c0b-4ef8-bb6d-6bb9bd380a25"),
            "servicio_id": UUID("f8eebc99-9c0b-4ef8-bb6d-6bb9bd380a89"),
            "personal_id": UUID("d6eebc99-9c0b-4ef8-bb6d-6bb9bd380a47"),
            "fecha_hora_inicio": hoy + timedelta(days=5, hours=13),
            "fecha_hora_fin": hoy + timedelta(days=5, hours=13, minutes=45),
            "cliente_nombre": "Luis Fernández Castro",
            "cliente_email": "luis.fernandez@email.com",
            "cliente_telefono": "954321098",
            "estado": EstadoCita.CONFIRMADA,
            "numero_confirmacion": "NICO-011-24",
        },
        # DÍA +5 - Cita 12: 19:00
        {
            "id": UUID("adb2c3d4-e5f6-7890-abcd-ef1234567902"),
            "negocio_id": UUID("c3eebc99-9c0b-4ef8-bb6d-6bb9bd380a34"),
            "usuario_id": UUID("b1eebc99-9c0b-4ef8-bb6d-6bb9bd380a22"),
            "servicio_id": UUID("faeebc99-9c0b-4ef8-bb6d-6bb9bd380a91"),
            "personal_id": UUID("d7eebc99-9c0b-4ef8-bb6d-6bb9bd380a48"),
            "fecha_hora_inicio": hoy + timedelta(days=5, hours=19),
            "fecha_hora_fin": hoy + timedelta(days=5, hours=19, minutes=20),
            "cliente_nombre": "María García López",
            "cliente_email": "maria.garcia@email.com",
            "cliente_telefono": "987654321",
            "estado": EstadoCita.CONFIRMADA,
            "numero_confirmacion": "NICO-012-24",
        },
    ]

    return citas


async def seed_users(session: AsyncSession) -> None:
    """Create mock users if they don't exist."""
    for user_data in MOCK_USERS:
        # Check if user already exists
        result = await session.execute(
            select(Usuario).where(Usuario.email == user_data["email"])
        )
        existing_user = result.scalar_one_or_none()

        if existing_user:
            logger.info(f"User {user_data['email']} already exists, skipping...")
            continue

        # Create new user
        usuario = Usuario(
            id=user_data["id"],
            email=user_data["email"],
            contrasena_hash=hashear_contrasena(user_data["contrasena"]),
            nombre_completo=user_data["nombre_completo"],
            telefono=user_data["telefono"],
            rol=user_data["rol"],
            activo=True,
        )
        session.add(usuario)
        logger.info(f"Created user: {user_data['email']} ({user_data['rol'].value})")

    await session.commit()


async def seed_negocios(session: AsyncSession) -> None:
    """Create mock businesses if they don't exist."""
    for negocio_data in MOCK_NEGOCIOS:
        result = await session.execute(
            select(Negocio).where(Negocio.id == negocio_data["id"])
        )
        existing_negocio = result.scalar_one_or_none()

        if existing_negocio:
            logger.info(f"Business '{negocio_data['nombre']}' already exists, skipping...")
            continue

        negocio = Negocio(**negocio_data)
        session.add(negocio)
        logger.info(f"Created business: {negocio_data['nombre']} (slug: {negocio_data['slug']})")

    await session.commit()


async def seed_horarios(session: AsyncSession) -> None:
    """Create business hours if they don't exist."""
    for horario_data in MOCK_HORARIOS:
        result = await session.execute(
            select(HorarioNegocio).where(
                (HorarioNegocio.negocio_id == horario_data["negocio_id"]) &
                (HorarioNegocio.dia_semana == horario_data["dia_semana"])
            )
        )
        existing_horario = result.scalar_one_or_none()

        if existing_horario:
            continue

        from datetime import time
        horario = HorarioNegocio(
            negocio_id=horario_data["negocio_id"],
            dia_semana=horario_data["dia_semana"],
            hora_apertura=time.fromisoformat(horario_data["hora_apertura"]),
            hora_cierre=time.fromisoformat(horario_data["hora_cierre"]),
            activo=True
        )
        session.add(horario)

    await session.commit()
    logger.info("Created business hours")


async def seed_citas(session: AsyncSession) -> None:
    """Create mock appointments if they don't exist."""
    citas_data = get_citas_mock()

    for cita_data in citas_data:
        result = await session.execute(
            select(Cita).where(Cita.id == cita_data["id"])
        )
        existing_cita = result.scalar_one_or_none()

        if existing_cita:
            continue

        cita = Cita(**cita_data)
        session.add(cita)

    await session.commit()
    logger.info(f"Created {len(citas_data)} mock appointments")


async def seed_servicios(session: AsyncSession) -> None:
    """Create mock services if they don't exist."""
    for servicio_data in MOCK_SERVICIOS:
        result = await session.execute(
            select(Servicio).where(Servicio.id == servicio_data["id"])
        )
        existing_servicio = result.scalar_one_or_none()

        if existing_servicio:
            logger.info(f"Service '{servicio_data['nombre']}' already exists, skipping...")
            continue

        servicio = Servicio(**servicio_data)
        session.add(servicio)
        logger.info(f"Created service: {servicio_data['nombre']} - S/.{servicio_data['precio_pen']} - {servicio_data['duracion_minutos']}min")

    await session.commit()


async def seed_personal(session: AsyncSession) -> None:
    """Create mock staff if they don't exist."""
    for personal_data in MOCK_PERSONAL:
        result = await session.execute(
            select(Personal).where(Personal.id == personal_data["id"])
        )
        existing_personal = result.scalar_one_or_none()

        if existing_personal:
            logger.info(f"Staff '{personal_data['nombre']}' already exists, skipping...")
            continue

        personal = Personal(**personal_data)
        session.add(personal)
        logger.info(f"Created staff: {personal_data['nombre']} ({personal_data['email']})")

    await session.commit()


async def seed_asignaciones(session: AsyncSession) -> None:
    """Assign staff to services."""
    for asignacion in MOCK_ASIGNACIONES:
        # Check if assignment already exists
        result = await session.execute(
            select(servicio_personal).where(
                (servicio_personal.c.personal_id == asignacion["personal_id"]) &
                (servicio_personal.c.servicio_id == asignacion["servicio_id"])
            )
        )
        existing = result.first()

        if existing:
            continue

        # Insert assignment
        await session.execute(
            servicio_personal.insert().values(
                personal_id=asignacion["personal_id"],
                servicio_id=asignacion["servicio_id"]
            )
        )

    await session.commit()
    logger.info("Created staff-service assignments")


async def run_seed() -> None:
    """Run all seed functions."""
    logger.info("Starting database seeding...")

    async with AsyncSessionLocal() as session:
        await seed_users(session)
        await seed_negocios(session)
        await seed_servicios(session)
        await seed_personal(session)
        await seed_asignaciones(session)
        await seed_horarios(session)
        await seed_citas(session)

    logger.info("")
    logger.info("=" * 80)
    logger.info("DATABASE SEEDING COMPLETED!")
    logger.info("=" * 80)
    logger.info("")
    logger.info("USERS:")
    logger.info("  Business Owners (password: Admin123!):")
    logger.info("    - juan.perez@barberia.com (El Corte Perfecto)")
    logger.info("    - nicolas.barber@email.com (Nico Barber)")
    logger.info("")
    logger.info("  Clients (password: Cliente123!):")
    logger.info("    - maria.garcia@email.com (María García López)")
    logger.info("    - carlos.rodriguez@email.com (Carlos Rodríguez Vargas)")
    logger.info("    - ana.martinez@email.com (Ana Martínez Silva)")
    logger.info("    - luis.fernandez@email.com (Luis Fernández Castro)")
    logger.info("")
    logger.info("BUSINESSES:")
    logger.info("  - El Corte Perfecto (slug: el-corte-perfecto)")
    logger.info("  - Nico Barber (slug: nico-barber)")
    logger.info("")
    logger.info("SERVICES:")
    logger.info("  El Corte Perfecto:")
    logger.info("    - Corte de Mujer (45min, S/.35)")
    logger.info("    - Corte de Hombre (30min, S/.25)")
    logger.info("    - Corte de Niño (20min, S/.15)")
    logger.info("  Nico Barber:")
    logger.info("    - Corte de Mujer (45min, S/.40)")
    logger.info("    - Corte de Hombre (30min, S/.30)")
    logger.info("    - Corte de Niño (20min, S/.18)")
    logger.info("")
    logger.info("STAFF:")
    logger.info("  El Corte Perfecto (2 barbers):")
    logger.info("    - Carlos Mendoza")
    logger.info("    - Miguel Torres")
    logger.info("  Nico Barber (4 barbers):")
    logger.info("    - Ricardo Salazar")
    logger.info("    - Andrés Campos")
    logger.info("    - Diego Romero")
    logger.info("    - Pablo Vega")
    logger.info("")
    logger.info("APPOINTMENTS (showing all states):")
    logger.info("  Past Appointments:")
    logger.info("    - 3 COMPLETADA (completed services)")
    logger.info("    - 1 CANCELADA (canceled by client)")
    logger.info("  Upcoming Appointments:")
    logger.info("    - 13 CONFIRMADA (confirmed, ready to go)")
    logger.info("    - 1 PENDIENTE (newly created, awaiting confirmation)")
    logger.info("    - 1 PENDIENTE_ACTUALIZACION (being edited)")
    logger.info("  Total: 19 appointments across both businesses")
    logger.info("")
    logger.info("BUSINESS HOURS:")
    logger.info("  El Corte Perfecto: Mon-Fri 09:00-19:00, Sat 09:00-14:00")
    logger.info("  Nico Barber: Mon-Fri 10:00-20:00, Sat 09:00-18:00")
    logger.info("")
    logger.info("=" * 80)


if __name__ == "__main__":
    asyncio.run(run_seed())
