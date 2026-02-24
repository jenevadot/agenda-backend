"""
Modelo ORM para la tabla negocios.
Almacena información de los salones de belleza registrados en la plataforma.
"""
import uuid

from sqlalchemy import Boolean, Column, DateTime, ForeignKey, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.database import Base
from app.utils.tiempo import ahora_lima


class Negocio(Base):
    """
    Modelo de negocio/salón de belleza.

    Un negocio es propiedad de un usuario con rol 'dueno_negocio'.
    Cada negocio tiene su propio personal, servicios, horarios y citas.
    """
    __tablename__ = "negocios"

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        comment="Identificador único del negocio"
    )
    dueno_id = Column(
        UUID(as_uuid=True),
        ForeignKey("usuarios.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
        comment="ID del usuario dueño del negocio"
    )
    nombre = Column(
        String(255),
        nullable=False,
        comment="Nombre del negocio"
    )
    slug = Column(
        String(100),
        unique=True,
        nullable=False,
        index=True,
        comment="Identificador URL amigable"
    )
    direccion = Column(
        String(500),
        nullable=True,
        comment="Dirección del negocio"
    )
    telefono = Column(
        String(20),
        nullable=True,
        comment="Teléfono de contacto del negocio"
    )
    activo = Column(
        Boolean,
        nullable=False,
        default=True,
        comment="Indicador de negocio activo"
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

    # Relaciones
    dueno = relationship("Usuario", back_populates="negocios")
    personal = relationship("Personal", back_populates="negocio", cascade="all, delete-orphan")
    servicios = relationship("Servicio", back_populates="negocio", cascade="all, delete-orphan")
    horarios = relationship("HorarioNegocio", back_populates="negocio", cascade="all, delete-orphan")
    excepciones = relationship("FechaExcepcion", back_populates="negocio", cascade="all, delete-orphan")
    citas = relationship("Cita", back_populates="negocio", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<Negocio(id={self.id}, nombre={self.nombre}, slug={self.slug})>"
