"""crear_tabla_usuarios

Revision ID: 001_usuarios
Revises:
Create Date: 2026-02-06

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '001_usuarios'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Crear tipo ENUM para rol de usuario (idempotent - skip if exists)
    op.execute("""
        DO $$ BEGIN
            CREATE TYPE rolusuario AS ENUM ('cliente', 'dueno_negocio');
        EXCEPTION
            WHEN duplicate_object THEN null;
        END $$;
    """)

    # Crear tabla usuarios
    op.create_table(
        'usuarios',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('email', sa.String(255), unique=True, nullable=False),
        sa.Column('contrasena_hash', sa.String(255), nullable=False),
        sa.Column('nombre_completo', sa.String(255), nullable=False),
        sa.Column('telefono', sa.String(20), nullable=False),
        sa.Column('rol', postgresql.ENUM('cliente', 'dueno_negocio', name='rolusuario', create_type=False), nullable=False, server_default='cliente'),
        sa.Column('activo', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('creado_en', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('actualizado_en', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
    )

    # Crear índice único en email
    op.create_index('ix_usuarios_email', 'usuarios', ['email'], unique=True)

    # Crear índice para usuarios activos por rol
    op.create_index(
        'idx_usuarios_rol_activo',
        'usuarios',
        ['rol'],
        postgresql_where=sa.text('activo = TRUE')
    )


def downgrade() -> None:
    # Eliminar índices
    op.drop_index('idx_usuarios_rol_activo', table_name='usuarios')
    op.drop_index('ix_usuarios_email', table_name='usuarios')

    # Eliminar tabla
    op.drop_table('usuarios')

    # Eliminar tipo ENUM
    op.execute('DROP TYPE rolusuario')
