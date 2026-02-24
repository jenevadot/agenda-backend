"""
Modelo ORM para la tabla servicios.
Almacena el catálogo de servicios ofrecidos por cada salón.
"""
import uuid
from decimal import Decimal

from sqlalchemy import Boolean, CheckConstraint, Column, DateTime, ForeignKey, Integer, Numeric, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.database import Base
from app.utils.tiempo import ahora_lima


class Servicio(Base):
    """
    Modelo de servicio ofrecido por el salón.

    Cada servicio pertenece a un único negocio y tiene
    una duración y precio definidos.
    """
    __tablename__ = "servicios"

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        comment="Identificador único del servicio"
    )
    negocio_id = Column(
        UUID(as_uuid=True),
        ForeignKey("negocios.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="ID del negocio al que pertenece"
    )
    nombre = Column(
        String(255),
        nullable=False,
        comment="Nombre del servicio"
    )
    duracion_minutos = Column(
        Integer,
        nullable=False,
        comment="Duración del servicio en minutos (15-480)"
    )
    precio_pen = Column(
        Numeric(10, 2),
        nullable=False,
        comment="Precio en soles peruanos"
    )
    activo = Column(
        Boolean,
        nullable=False,
        default=True,
        comment="Indicador de servicio activo"
    )
    creado_en = Column(
        DateTime(timezone=True),
        nullable=False,
        default=ahora_lima,
        comment="Fecha de creación"
    )
    actualizado_en = Column(
        DateTime(timezone=True),
        nullable=False,
        default=ahora_lima,
        onupdate=ahora_lima,
        comment="Última actualización"
    )

    # Constraints de validación
    __table_args__ = (
        CheckConstraint(
            'duracion_minutos >= 15 AND duracion_minutos <= 480',
            name='ck_servicio_duracion'
        ),
        CheckConstraint(
            'precio_pen > 0',
            name='ck_servicio_precio'
        ),
    )

    # Relaciones
    negocio = relationship("Negocio", back_populates="servicios")
    personal = relationship(
        "Personal",
        secondary="servicio_personal",
        back_populates="servicios"
    )
    citas = relationship("Cita", back_populates="servicio")

    def __repr__(self) -> str:
        return f"<Servicio(id={self.id}, nombre={self.nombre}, duracion={self.duracion_minutos}min)>"
