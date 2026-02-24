"""
Modelo ORM para la tabla personal.
Almacena información de los empleados del salón que pueden realizar servicios.
"""
import uuid

from sqlalchemy import Boolean, Column, DateTime, ForeignKey, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.database import Base
from app.utils.tiempo import ahora_lima


class Personal(Base):
    """
    Modelo de personal/empleado del salón.

    Cada miembro del personal pertenece a un único negocio
    y puede estar calificado para realizar uno o más servicios.
    """
    __tablename__ = "personal"

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        comment="Identificador único del personal"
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
        comment="Nombre del personal"
    )
    email = Column(
        String(255),
        nullable=False,
        comment="Email del personal"
    )
    activo = Column(
        Boolean,
        nullable=False,
        default=True,
        comment="Indicador de personal activo"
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

    # Constraint: email único por negocio
    __table_args__ = (
        UniqueConstraint(
            'negocio_id', 'email',
            name='uq_personal_negocio_email'
        ),
    )

    # Relaciones
    negocio = relationship("Negocio", back_populates="personal")
    servicios = relationship(
        "Servicio",
        secondary="servicio_personal",
        back_populates="personal"
    )
    citas = relationship("Cita", back_populates="personal")

    def __repr__(self) -> str:
        return f"<Personal(id={self.id}, nombre={self.nombre}, negocio_id={self.negocio_id})>"
