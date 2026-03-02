"""Agregar no_show al enum EstadoCita y crear tabla feedback_citas

Revision ID: 011_no_show_y_feedback
Revises: 010_indices
Create Date: 2026-02-23
"""
import sqlalchemy as sa
from alembic import op

# revision identifiers
revision = '011_no_show_y_feedback'
down_revision = '010_indices'
branch_labels = None
depends_on = None


def upgrade():
    """
    1. Agrega valor 'no_show' al enum estadocita.
    2. Crea tabla feedback_citas con enum satisfaccioncita.

    NOTA: ALTER TYPE ... ADD VALUE requiere COMMIT previo en PostgreSQL
    para ejecutarse fuera de una transacción.
    """
    connection = op.get_bind()

    # 1. Agregar 'no_show' al enum estadocita
    # Requiere salir de la transacción actual primero
    connection.execute(sa.text("COMMIT"))
    connection.execute(sa.text("ALTER TYPE estadocita ADD VALUE IF NOT EXISTS 'no_show'"))
    connection.execute(sa.text("BEGIN"))

    # 2. Crear enum para satisfacción (IF NOT EXISTS no es soportado por CREATE TYPE)
    connection.execute(sa.text(
        "DO $$ BEGIN "
        "CREATE TYPE satisfaccioncita AS ENUM ('satisfecho', 'normal', 'no_satisfecho'); "
        "EXCEPTION WHEN duplicate_object THEN NULL; "
        "END $$"
    ))

    # 3. Crear tabla feedback_citas (solo si no existe)
    connection.execute(sa.text(
        "CREATE TABLE IF NOT EXISTS feedback_citas ("
        "  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),"
        "  cita_id UUID NOT NULL REFERENCES citas(id) ON DELETE CASCADE,"
        "  satisfaccion satisfaccioncita NOT NULL,"
        "  motivos TEXT[] NOT NULL DEFAULT '{}',"
        "  recomienda BOOLEAN NOT NULL,"
        "  comentario VARCHAR(500),"
        "  creado_en TIMESTAMPTZ NOT NULL DEFAULT NOW()"
        ")"
    ))

    # 4. Unique constraint en cita_id (1 feedback por cita)
    connection.execute(sa.text(
        "DO $$ BEGIN "
        "ALTER TABLE feedback_citas ADD CONSTRAINT uq_feedback_cita_id UNIQUE (cita_id); "
        "EXCEPTION WHEN duplicate_table OR duplicate_object THEN NULL; "
        "END $$"
    ))

    # 5. Índice en cita_id para búsquedas rápidas
    connection.execute(sa.text(
        "CREATE INDEX IF NOT EXISTS ix_feedback_citas_cita_id ON feedback_citas (cita_id)"
    ))


def downgrade():
    """Revierte la migración: elimina tabla feedback_citas y enum satisfaccioncita."""

    # Eliminar tabla
    op.drop_index('ix_feedback_citas_cita_id', table_name='feedback_citas')
    op.drop_constraint('uq_feedback_cita_id', 'feedback_citas', type_='unique')
    op.drop_table('feedback_citas')

    # Eliminar enum de satisfacción
    connection = op.get_bind()
    connection.execute(sa.text("COMMIT"))
    connection.execute(sa.text("DROP TYPE IF EXISTS satisfaccioncita"))
    connection.execute(sa.text("BEGIN"))

    # Nota: PostgreSQL no permite eliminar valores de un enum.
    # 'no_show' no se puede revertir del enum estadocita sin recrearlo.
