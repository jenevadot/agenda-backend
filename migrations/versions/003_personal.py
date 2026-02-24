"""crear_tabla_personal

Revision ID: 003_personal
Revises: 002_negocios
Create Date: 2026-02-06

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '003_personal'
down_revision: Union[str, None] = '002_negocios'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Crear tabla personal
    op.create_table(
        'personal',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('negocio_id', postgresql.UUID(as_uuid=True),
                  sa.ForeignKey('negocios.id', ondelete='CASCADE'), nullable=False),
        sa.Column('nombre', sa.String(255), nullable=False),
        sa.Column('email', sa.String(255), nullable=False),
        sa.Column('activo', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('creado_en', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('actualizado_en', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
    )

    # Crear índice en negocio_id
    op.create_index('ix_personal_negocio_id', 'personal', ['negocio_id'])

    # Crear constraint de unicidad compuesto (email único por negocio)
    op.create_unique_constraint(
        'uq_personal_negocio_email',
        'personal',
        ['negocio_id', 'email']
    )

    # Crear índice para personal activo por negocio
    op.create_index(
        'idx_personal_negocio_activo',
        'personal',
        ['negocio_id', 'activo'],
        postgresql_where=sa.text('activo = TRUE')
    )


def downgrade() -> None:
    # Eliminar índices y constraints
    op.drop_index('idx_personal_negocio_activo', table_name='personal')
    op.drop_constraint('uq_personal_negocio_email', 'personal')
    op.drop_index('ix_personal_negocio_id', table_name='personal')

    # Eliminar tabla
    op.drop_table('personal')
