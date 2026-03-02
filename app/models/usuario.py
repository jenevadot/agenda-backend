"""
Modelo ORM para la tabla usuarios.
Almacena información de usuarios del sistema (clientes y dueños de negocio).
"""
import uuid
from enum import Enum as PyEnum

from sqlalchemy import Boolean, Column, DateTime, Enum, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.database import Base
from app.utils.tiempo import ahora_lima


class RolUsuario(str, PyEnum):
    """Roles disponibles para usuarios del sistema."""
    CLIENTE = "cliente"
    DUENO_NEGOCIO = "dueno_negocio"


class Usuario(Base):
    """
    Modelo de usuario del sistema.

    Soporta dos roles:
    - cliente: Puede crear citas y gestionar sus reservas
    - dueno_negocio: Puede administrar negocios, servicios, personal y ver todas las citas
    """
    __tablename__ = "usuarios"

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        comment="Identificador único del usuario"
    )
    email = Column(
        String(255),
        unique=True,
        nullable=False,
        index=True,
        comment="Email del usuario para autenticación"
    )
    contrasena_hash = Column(
        String(255),
        nullable=False,
        comment="Contraseña hasheada con bcrypt"
    )
    nombre_completo = Column(
        String(255),
        nullable=False,
        comment="Nombre completo del usuario"
    )
    telefono = Column(
        String(20),
        nullable=False,
        comment="Número de teléfono"
    )
    rol = Column(
        Enum(RolUsuario, values_callable=lambda x: [e.value for e in x]),
        nullable=False,
        default=RolUsuario.CLIENTE,
        comment="Rol del usuario (cliente, dueno_negocio)"
    )
    activo = Column(
        Boolean,
        nullable=False,
        default=True,
        comment="Indicador de usuario activo"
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
    negocios = relationship("Negocio", back_populates="dueno")
    citas = relationship("Cita", back_populates="usuario")
    preferencias = relationship(
        "PreferenciasUsuario",
        back_populates="usuario",
        uselist=False,
        cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<Usuario(id={self.id}, email={self.email}, rol={self.rol.value})>"
