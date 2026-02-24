"""crear_tabla_fechas_excepcion

Revision ID: 007_fechas_exc
Revises: 006_horarios_neg
Create Date: 2026-02-06

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '007_fechas_exc'
down_revision: Union[str, None] = '006_horarios_neg'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Crear tabla fechas_excepcion
    op.create_table(
        'fechas_excepcion',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('negocio_id', postgresql.UUID(as_uuid=True),
                  sa.ForeignKey('negocios.id', ondelete='CASCADE'),
                  nullable=False),
        sa.Column('fecha_excepcion', sa.Date(), nullable=False),
        sa.Column('motivo', sa.String(255), nullable=False),
        sa.Column('creado_en', sa.DateTime(timezone=True), nullable=False),
    )

    # Índice en negocio_id para consultas eficientes
    op.create_index(
        'ix_fechas_excepcion_negocio_id',
        'fechas_excepcion',
        ['negocio_id']
    )

    # Índice en fecha_excepcion para consultas por rango de fechas
    op.create_index(
        'ix_fechas_excepcion_fecha',
        'fechas_excepcion',
        ['fecha_excepcion']
    )

    # Constraint único: una sola excepción por fecha por negocio
    op.create_unique_constraint(
        'uq_excepcion_negocio_fecha',
        'fechas_excepcion',
        ['negocio_id', 'fecha_excepcion']
    )


def downgrade() -> None:
    # Eliminar constraint único
    op.drop_constraint('uq_excepcion_negocio_fecha', 'fechas_excepcion')

    # Eliminar índices
    op.drop_index('ix_fechas_excepcion_fecha', table_name='fechas_excepcion')
    op.drop_index('ix_fechas_excepcion_negocio_id', table_name='fechas_excepcion')

    # Eliminar tabla
    op.drop_table('fechas_excepcion')
