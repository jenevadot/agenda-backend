"""
Modelo ORM para la tabla feedback_citas.
Almacena el feedback del cliente sobre su experiencia en la cita.
"""
import uuid

from sqlalchemy import Boolean, Column, DateTime, Enum, ForeignKey, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID, ARRAY
from sqlalchemy.orm import relationship

from app.database import Base
from app.utils.tiempo import ahora_lima


class FeedbackCita(Base):
    """
    Feedback del cliente sobre una cita realizada.

    Cada cita puede tener como máximo un feedback (relación 1:1).
    """
    __tablename__ = "feedback_citas"

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        comment="Identificador único del feedback"
    )
    cita_id = Column(
        UUID(as_uuid=True),
        ForeignKey("citas.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        comment="ID de la cita relacionada (único: 1 feedback por cita)"
    )

    # Respuestas del cuestionario
    satisfaccion = Column(
        Enum('satisfecho', 'normal', 'no_satisfecho', name='satisfaccioncita'),
        nullable=False,
        comment="Satisfacción general del cliente"
    )
    motivos = Column(
        ARRAY(String),
        nullable=False,
        default=list,
        comment="Motivos de la opinión (tecnica, higiene, duracion, puntualidad, comunicacion)"
    )
    recomienda = Column(
        Boolean,
        nullable=False,
        comment="Si el cliente recomendaría la barbería"
    )
    comentario = Column(
        String(500),
        nullable=True,
        comment="Comentario libre del cliente (máx 500 chars)"
    )

    # Timestamp
    creado_en = Column(
        DateTime(timezone=True),
        nullable=False,
        default=ahora_lima,
        comment="Fecha de creación del feedback"
    )

    __table_args__ = (
        UniqueConstraint('cita_id', name='uq_feedback_cita_id'),
    )

    # Relación
    cita = relationship("Cita", back_populates="feedback")

    def __repr__(self) -> str:
        return f"<FeedbackCita(id={self.id}, cita_id={self.cita_id}, satisfaccion={self.satisfaccion})>"
