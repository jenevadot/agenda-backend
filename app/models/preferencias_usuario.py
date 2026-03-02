"""
Modelo ORM para la tabla preferencias_usuario.
Almacena preferencias personales del cliente para futuras recomendaciones.
"""
import uuid

from sqlalchemy import Column, DateTime, ForeignKey, Text
from sqlalchemy.dialects.postgresql import ARRAY, UUID
from sqlalchemy import String
from sqlalchemy.orm import relationship

from app.database import Base
from app.utils.tiempo import ahora_lima


class PreferenciasUsuario(Base):
    """
    Preferencias personales de un usuario cliente.

    Almacena días preferentes, negocio y personal favorito, y comentarios
    para uso en recomendaciones. Un usuario tiene como máximo un registro (unique).
    """
    __tablename__ = "preferencias_usuario"

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        comment="Identificador único de las preferencias"
    )
    usuario_id = Column(
        UUID(as_uuid=True),
        ForeignKey("usuarios.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
        index=True,
        comment="ID del usuario propietario de las preferencias"
    )
    dias_preferentes = Column(
        ARRAY(String),
        nullable=False,
        default=list,
        comment="Días de la semana preferidos (lunes, martes, ...)"
    )
    negocio_id = Column(
        UUID(as_uuid=True),
        ForeignKey("negocios.id", ondelete="SET NULL"),
        nullable=True,
        comment="Negocio preferido del usuario"
    )
    personal_id = Column(
        UUID(as_uuid=True),
        ForeignKey("personal.id", ondelete="SET NULL"),
        nullable=True,
        comment="Profesional preferido del usuario"
    )
    comentario = Column(
        Text,
        nullable=True,
        comment="Comentario adicional del usuario sobre sus preferencias"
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
    usuario = relationship("Usuario", back_populates="preferencias")
    negocio = relationship("Negocio")
    personal = relationship("Personal")

    def __repr__(self) -> str:
        return f"<PreferenciasUsuario(id={self.id}, usuario_id={self.usuario_id})>"
