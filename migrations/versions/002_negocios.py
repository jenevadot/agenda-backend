"""crear_tabla_negocios

Revision ID: 002_negocios
Revises: 001_usuarios
Create Date: 2026-02-06

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '002_negocios'
down_revision: Union[str, None] = '001_usuarios'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Crear tabla negocios
    op.create_table(
        'negocios',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('dueno_id', postgresql.UUID(as_uuid=True),
                  sa.ForeignKey('usuarios.id', ondelete='RESTRICT'), nullable=False),
        sa.Column('nombre', sa.String(255), nullable=False),
        sa.Column('slug', sa.String(100), unique=True, nullable=False),
        sa.Column('direccion', sa.String(500), nullable=True),
        sa.Column('telefono', sa.String(20), nullable=True),
        sa.Column('activo', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('creado_en', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('actualizado_en', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
    )

    # Crear índice único en slug
    op.create_index('ix_negocios_slug', 'negocios', ['slug'], unique=True)

    # Crear índice en dueno_id para consultas
    op.create_index('ix_negocios_dueno_id', 'negocios', ['dueno_id'])

    # Crear índice para negocios activos
    op.create_index(
        'idx_negocios_activo',
        'negocios',
        ['activo'],
        postgresql_where=sa.text('activo = TRUE')
    )


def downgrade() -> None:
    # Eliminar índices
    op.drop_index('idx_negocios_activo', table_name='negocios')
    op.drop_index('ix_negocios_dueno_id', table_name='negocios')
    op.drop_index('ix_negocios_slug', table_name='negocios')

    # Eliminar tabla
    op.drop_table('negocios')
