"""
Tabla de asociación servicio_personal.
Relación muchos-a-muchos entre servicios y personal.
"""
from sqlalchemy import Column, ForeignKey, Table
from sqlalchemy.dialects.postgresql import UUID

from app.database import Base

# Tabla de asociación (no necesita modelo, solo Table)
servicio_personal = Table(
    'servicio_personal',
    Base.metadata,
    Column(
        'servicio_id',
        UUID(as_uuid=True),
        ForeignKey('servicios.id', ondelete='CASCADE'),
        primary_key=True,
        comment="ID del servicio"
    ),
    Column(
        'personal_id',
        UUID(as_uuid=True),
        ForeignKey('personal.id', ondelete='CASCADE'),
        primary_key=True,
        comment="ID del personal calificado"
    )
)
