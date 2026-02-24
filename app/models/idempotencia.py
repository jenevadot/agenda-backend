"""
Modelo ORM para la tabla claves_idempotencia.
Almacena claves de idempotencia para prevenir reservas duplicadas.
"""
import uuid
from datetime import timedelta

from sqlalchemy import Column, DateTime, Integer, String
from sqlalchemy.dialects.postgresql import JSONB, UUID

from app.database import Base
from app.utils.tiempo import ahora_lima


def calcular_expiracion():
    """Calcula la fecha de expiración (24 horas desde ahora)."""
    return ahora_lima() + timedelta(hours=24)


class ClaveIdempotencia(Base):
    """
    Modelo de clave de idempotencia.

    Almacena las claves de idempotencia junto con el hash de la solicitud
    y la respuesta cacheada para evitar procesamiento duplicado.
    """
    __tablename__ = "claves_idempotencia"

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        comment="Identificador único del registro"
    )
    clave_idempotencia = Column(
        String(255),
        unique=True,
        nullable=False,
        index=True,
        comment="Clave de idempotencia enviada por el cliente"
    )
    hash_solicitud = Column(
        String(64),
        nullable=False,
        comment="Hash SHA-256 del cuerpo de la solicitud"
    )
    estado_respuesta = Column(
        Integer,
        nullable=False,
        comment="Código HTTP de la respuesta original"
    )
    cuerpo_respuesta = Column(
        JSONB,
        nullable=False,
        comment="Cuerpo de la respuesta original en JSON"
    )
    creado_en = Column(
        DateTime(timezone=True),
        nullable=False,
        default=ahora_lima,
        comment="Fecha de creación"
    )
    expira_en = Column(
        DateTime(timezone=True),
        nullable=False,
        default=calcular_expiracion,
        index=True,
        comment="Fecha de expiración (24 horas después de creación)"
    )

    def __repr__(self) -> str:
        return f"<ClaveIdempotencia(clave={self.clave_idempotencia[:8]}..., estado={self.estado_respuesta})>"
