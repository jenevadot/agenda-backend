"""009_crear_tabla_idempotencia

Revision ID: 009_idempotencia
Revises: 008_citas
Create Date: 2026-02-06

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '009_idempotencia'
down_revision: Union[str, None] = '008_citas'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Crear tabla claves_idempotencia
    op.create_table(
        'claves_idempotencia',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False, comment='Identificador único del registro'),
        sa.Column('clave_idempotencia', sa.String(length=255), nullable=False, comment='Clave de idempotencia enviada por el cliente'),
        sa.Column('hash_solicitud', sa.String(length=64), nullable=False, comment='Hash SHA-256 del cuerpo de la solicitud'),
        sa.Column('estado_respuesta', sa.Integer(), nullable=False, comment='Código HTTP de la respuesta original'),
        sa.Column('cuerpo_respuesta', postgresql.JSONB(), nullable=False, comment='Cuerpo de la respuesta original en JSON'),
        sa.Column('creado_en', sa.DateTime(timezone=True), nullable=False, comment='Fecha de creación'),
        sa.Column('expira_en', sa.DateTime(timezone=True), nullable=False, comment='Fecha de expiración (24 horas después de creación)'),
        sa.PrimaryKeyConstraint('id')
    )

    # Índices
    op.create_index('ix_idempotencia_clave', 'claves_idempotencia', ['clave_idempotencia'], unique=True)
    op.create_index('ix_idempotencia_expira', 'claves_idempotencia', ['expira_en'], unique=False)


def downgrade() -> None:
    # Eliminar índices
    op.drop_index('ix_idempotencia_expira', table_name='claves_idempotencia')
    op.drop_index('ix_idempotencia_clave', table_name='claves_idempotencia')

    # Eliminar tabla
    op.drop_table('claves_idempotencia')
