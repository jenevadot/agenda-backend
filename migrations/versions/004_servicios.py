"""crear_tabla_servicios

Revision ID: 004_servicios
Revises: 003_personal
Create Date: 2026-02-06

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '004_servicios'
down_revision: Union[str, None] = '003_personal'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Crear tabla servicios
    op.create_table(
        'servicios',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('negocio_id', postgresql.UUID(as_uuid=True),
                  sa.ForeignKey('negocios.id', ondelete='CASCADE'), nullable=False),
        sa.Column('nombre', sa.String(255), nullable=False),
        sa.Column('duracion_minutos', sa.Integer(), nullable=False),
        sa.Column('precio_pen', sa.Numeric(10, 2), nullable=False),
        sa.Column('activo', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('creado_en', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('actualizado_en', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
    )

    # Crear índice en negocio_id
    op.create_index('ix_servicios_negocio_id', 'servicios', ['negocio_id'])

    # Crear CHECK constraints
    op.create_check_constraint(
        'ck_servicio_duracion',
        'servicios',
        'duracion_minutos >= 15 AND duracion_minutos <= 480'
    )

    op.create_check_constraint(
        'ck_servicio_precio',
        'servicios',
        'precio_pen > 0'
    )

    # Crear índice para servicios activos por negocio
    op.create_index(
        'idx_servicios_negocio_activo',
        'servicios',
        ['negocio_id', 'activo'],
        postgresql_where=sa.text('activo = TRUE')
    )

    # Crear índice para búsqueda por nombre
    op.create_index(
        'idx_servicios_negocio_nombre',
        'servicios',
        ['negocio_id', 'nombre'],
        postgresql_where=sa.text('activo = TRUE')
    )


def downgrade() -> None:
    # Eliminar índices y constraints
    op.drop_index('idx_servicios_negocio_nombre', table_name='servicios')
    op.drop_index('idx_servicios_negocio_activo', table_name='servicios')
    op.drop_constraint('ck_servicio_precio', 'servicios')
    op.drop_constraint('ck_servicio_duracion', 'servicios')
    op.drop_index('ix_servicios_negocio_id', table_name='servicios')

    # Eliminar tabla
    op.drop_table('servicios')
