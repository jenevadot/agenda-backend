"""
Modelo ORM para la tabla horarios_negocio.
Define los horarios de apertura y cierre por día de la semana para cada negocio.
"""
import uuid

from sqlalchemy import Boolean, CheckConstraint, Column, DateTime, ForeignKey, Integer, Time, Index
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.database import Base
from app.utils.tiempo import ahora_lima


# Constantes para días de la semana
DIAS_SEMANA = {
    0: "Lunes",
    1: "Martes",
    2: "Miércoles",
    3: "Jueves",
    4: "Viernes",
    5: "Sábado",
    6: "Domingo"
}


class HorarioNegocio(Base):
    """
    Modelo de horario de negocio por día de la semana.

    Define las horas de apertura y cierre para cada día de la semana.
    Solo puede haber un horario activo por día por negocio.
    """
    __tablename__ = "horarios_negocio"

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        comment="Identificador único del horario"
    )
    negocio_id = Column(
        UUID(as_uuid=True),
        ForeignKey("negocios.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="ID del negocio al que pertenece"
    )
    dia_semana = Column(
        Integer,
        nullable=False,
        comment="Día de la semana (0=Lunes, 6=Domingo)"
    )
    hora_apertura = Column(
        Time,
        nullable=False,
        comment="Hora de apertura del negocio"
    )
    hora_cierre = Column(
        Time,
        nullable=False,
        comment="Hora de cierre del negocio"
    )
    activo = Column(
        Boolean,
        nullable=False,
        default=True,
        comment="Indicador de horario activo"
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
            'dia_semana >= 0 AND dia_semana <= 6',
            name='ck_horario_dia_semana'
        ),
        CheckConstraint(
            'hora_apertura < hora_cierre',
            name='ck_horario_horas'
        ),
        # Índice parcial para unicidad de día por negocio (solo activos)
        Index(
            'idx_horarios_negocio_dia_activo',
            'negocio_id',
            'dia_semana',
            unique=True,
            postgresql_where=(activo == True)
        ),
    )

    # Relaciones
    negocio = relationship("Negocio", back_populates="horarios")

    @property
    def dia_nombre(self) -> str:
        """Retorna el nombre del día de la semana."""
        return DIAS_SEMANA.get(self.dia_semana, "Desconocido")

    def __repr__(self) -> str:
        return f"<HorarioNegocio(id={self.id}, dia={self.dia_nombre}, {self.hora_apertura}-{self.hora_cierre})>"
