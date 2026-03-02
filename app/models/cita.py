"""
Modelo ORM para la tabla citas.
Almacena las reservas de clientes incluyendo información del servicio,
personal asignado, horario y estado de la cita.
"""
import uuid
from enum import Enum as PyEnum

from sqlalchemy import Boolean, Column, DateTime, Enum, ForeignKey, Index, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.database import Base
from app.utils.tiempo import ahora_lima
from app.utils.codigo_confirmacion import generar_codigo_confirmacion


class EstadoCita(str, PyEnum):
    """Estados posibles de una cita."""
    PENDIENTE = "pendiente"
    CONFIRMADA = "confirmada"
    PENDIENTE_ACTUALIZACION = "pendiente_actualizacion"
    CANCELADA = "cancelada"
    COMPLETADA = "completada"
    NO_SHOW = "no_show"


class Cita(Base):
    """
    Modelo de cita/reserva de cliente.

    Una cita representa una reserva de un servicio específico
    con un miembro del personal en un horario determinado.
    """
    __tablename__ = "citas"

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        comment="Identificador único de la cita"
    )
    negocio_id = Column(
        UUID(as_uuid=True),
        ForeignKey("negocios.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="ID del negocio donde se realiza la cita"
    )
    usuario_id = Column(
        UUID(as_uuid=True),
        ForeignKey("usuarios.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
        comment="ID del usuario (NULL para invitados)"
    )
    servicio_id = Column(
        UUID(as_uuid=True),
        ForeignKey("servicios.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
        comment="ID del servicio reservado"
    )
    personal_id = Column(
        UUID(as_uuid=True),
        ForeignKey("personal.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
        comment="ID del personal asignado"
    )

    # Horario de la cita
    fecha_hora_inicio = Column(
        DateTime(timezone=True),
        nullable=False,
        comment="Fecha y hora de inicio de la cita"
    )
    fecha_hora_fin = Column(
        DateTime(timezone=True),
        nullable=False,
        comment="Fecha y hora de fin de la cita"
    )

    # Información del cliente
    cliente_nombre = Column(
        String(255),
        nullable=False,
        comment="Nombre del cliente"
    )
    cliente_email = Column(
        String(255),
        nullable=False,
        comment="Email del cliente"
    )
    cliente_telefono = Column(
        String(20),
        nullable=False,
        comment="Teléfono del cliente"
    )

    # Estado y confirmación
    estado = Column(
        Enum(EstadoCita, values_callable=lambda x: [e.value for e in x]),
        nullable=False,
        default=EstadoCita.CONFIRMADA,
        comment="Estado de la cita"
    )
    numero_confirmacion = Column(
        String(12),
        unique=True,
        nullable=False,
        default=generar_codigo_confirmacion,
        comment="Código único de confirmación"
    )

    # Timestamps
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

    # Índices compuestos para optimización de consultas
    __table_args__ = (
        # Índice crítico para consultas de solapamiento y prevención de doble booking
        Index(
            'ix_citas_solapamiento',
            'personal_id',
            'fecha_hora_inicio',
            'fecha_hora_fin',
            'estado'
        ),
        # Índice para consultas de agenda por negocio
        Index(
            'ix_citas_negocio_fecha',
            'negocio_id',
            'fecha_hora_inicio'
        ),
    )

    # Relaciones
    negocio = relationship("Negocio", back_populates="citas")
    usuario = relationship("Usuario", back_populates="citas")
    servicio = relationship("Servicio", back_populates="citas")
    personal = relationship("Personal", back_populates="citas")
    feedback = relationship("FeedbackCita", back_populates="cita", uselist=False)

    def __repr__(self) -> str:
        return f"<Cita(id={self.id}, confirmacion={self.numero_confirmacion}, estado={self.estado.value})>"
