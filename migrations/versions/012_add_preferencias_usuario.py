"""Crear tabla preferencias_usuario

Revision ID: 012_add_preferencias_usuario
Revises: 011_no_show_y_feedback
Create Date: 2026-02-25
"""
import sqlalchemy as sa
from alembic import op

# revision identifiers
revision = '012_add_preferencias_usuario'
down_revision = '011_no_show_y_feedback'
branch_labels = None
depends_on = None


def upgrade():
    """Crea la tabla preferencias_usuario."""
    connection = op.get_bind()

    connection.execute(sa.text("""
        CREATE TABLE IF NOT EXISTS preferencias_usuario (
            id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            usuario_id UUID NOT NULL UNIQUE REFERENCES usuarios(id) ON DELETE CASCADE,
            dias_preferentes TEXT[] NOT NULL DEFAULT '{}',
            negocio_id UUID REFERENCES negocios(id) ON DELETE SET NULL,
            personal_id UUID REFERENCES personal(id) ON DELETE SET NULL,
            comentario TEXT,
            creado_en TIMESTAMPTZ NOT NULL DEFAULT NOW(),
            actualizado_en TIMESTAMPTZ NOT NULL DEFAULT NOW()
        )
    """))

    connection.execute(sa.text(
        "CREATE INDEX IF NOT EXISTS ix_preferencias_usuario_id "
        "ON preferencias_usuario (usuario_id)"
    ))


def downgrade():
    """Elimina la tabla preferencias_usuario."""
    op.drop_index('ix_preferencias_usuario_id', table_name='preferencias_usuario')
    op.drop_table('preferencias_usuario')
