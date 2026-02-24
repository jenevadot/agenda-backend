"""crear_tabla_horarios_negocio

Revision ID: 006_horarios_neg
Revises: 005_servicio_pers
Create Date: 2026-02-06

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '006_horarios_neg'
down_revision: Union[str, None] = '005_servicio_pers'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Crear tabla horarios_negocio
    op.create_table(
        'horarios_negocio',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('negocio_id', postgresql.UUID(as_uuid=True),
                  sa.ForeignKey('negocios.id', ondelete='CASCADE'),
                  nullable=False),
        sa.Column('dia_semana', sa.Integer(), nullable=False),
        sa.Column('hora_apertura', sa.Time(), nullable=False),
        sa.Column('hora_cierre', sa.Time(), nullable=False),
        sa.Column('activo', sa.Boolean(), nullable=False, default=True),
        sa.Column('creado_en', sa.DateTime(timezone=True), nullable=False),
        sa.Column('actualizado_en', sa.DateTime(timezone=True), nullable=False),
    )

    # Índice en negocio_id para consultas eficientes
    op.create_index(
        'ix_horarios_negocio_negocio_id',
        'horarios_negocio',
        ['negocio_id']
    )

    # Constraint: día de la semana entre 0 y 6
    op.create_check_constraint(
        'ck_horario_dia_semana',
        'horarios_negocio',
        'dia_semana >= 0 AND dia_semana <= 6'
    )

    # Constraint: hora de apertura debe ser anterior a hora de cierre
    op.create_check_constraint(
        'ck_horario_horas',
        'horarios_negocio',
        'hora_apertura < hora_cierre'
    )

    # Índice único parcial: solo un horario activo por día por negocio
    op.execute('''
        CREATE UNIQUE INDEX idx_horarios_negocio_dia_activo
        ON horarios_negocio (negocio_id, dia_semana)
        WHERE activo = true
    ''')


def downgrade() -> None:
    # Eliminar índice único parcial
    op.drop_index('idx_horarios_negocio_dia_activo', table_name='horarios_negocio')

    # Eliminar constraints
    op.drop_constraint('ck_horario_horas', 'horarios_negocio')
    op.drop_constraint('ck_horario_dia_semana', 'horarios_negocio')

    # Eliminar índice
    op.drop_index('ix_horarios_negocio_negocio_id', table_name='horarios_negocio')

    # Eliminar tabla
    op.drop_table('horarios_negocio')
