"""
Modelo ORM para la tabla fechas_excepcion.
Almacena los días no laborables (feriados, vacaciones) de cada negocio.
"""
import uuid

from sqlalchemy import Column, Date, DateTime, ForeignKey, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.database import Base
from app.utils.tiempo import ahora_lima


class FechaExcepcion(Base):
    """
    Modelo de fecha de excepción (día no laborable).

    Define fechas específicas en las que el negocio no opera,
    como feriados, vacaciones o cierres programados.
    """
    __tablename__ = "fechas_excepcion"

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        comment="Identificador único de la excepción"
    )
    negocio_id = Column(
        UUID(as_uuid=True),
        ForeignKey("negocios.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="ID del negocio al que pertenece"
    )
    fecha_excepcion = Column(
        Date,
        nullable=False,
        index=True,
        comment="Fecha de excepción"
    )
    motivo = Column(
        String(255),
        nullable=False,
        comment="Motivo o razón del cierre"
    )
    creado_en = Column(
        DateTime(timezone=True),
        nullable=False,
        default=ahora_lima,
        comment="Fecha de creación"
    )

    # Constraint: una sola excepción por fecha por negocio
    __table_args__ = (
        UniqueConstraint(
            'negocio_id', 'fecha_excepcion',
            name='uq_excepcion_negocio_fecha'
        ),
    )

    # Relaciones
    negocio = relationship("Negocio", back_populates="excepciones")

    def __repr__(self) -> str:
        return f"<FechaExcepcion(id={self.id}, fecha={self.fecha_excepcion}, motivo={self.motivo})>"
