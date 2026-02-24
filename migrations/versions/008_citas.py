"""008_crear_tabla_citas

Revision ID: 008_citas
Revises: 007_fechas_exc
Create Date: 2026-02-06

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '008_citas'
down_revision: Union[str, None] = '007_fechas_exc'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Crear tipo ENUM para estado de cita si no existe
    op.execute("""
        DO $$ BEGIN
            CREATE TYPE estadocita AS ENUM ('pendiente', 'confirmada', 'pendiente_actualizacion', 'cancelada', 'completada');
        EXCEPTION
            WHEN duplicate_object THEN null;
        END $$;
    """)

    # Crear tabla citas
    op.create_table(
        'citas',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False, comment='Identificador único de la cita'),
        sa.Column('negocio_id', postgresql.UUID(as_uuid=True), nullable=False, comment='ID del negocio donde se realiza la cita'),
        sa.Column('usuario_id', postgresql.UUID(as_uuid=True), nullable=True, comment='ID del usuario (NULL para invitados)'),
        sa.Column('servicio_id', postgresql.UUID(as_uuid=True), nullable=False, comment='ID del servicio reservado'),
        sa.Column('personal_id', postgresql.UUID(as_uuid=True), nullable=False, comment='ID del personal asignado'),
        sa.Column('fecha_hora_inicio', sa.DateTime(timezone=True), nullable=False, comment='Fecha y hora de inicio de la cita'),
        sa.Column('fecha_hora_fin', sa.DateTime(timezone=True), nullable=False, comment='Fecha y hora de fin de la cita'),
        sa.Column('cliente_nombre', sa.String(length=255), nullable=False, comment='Nombre del cliente'),
        sa.Column('cliente_email', sa.String(length=255), nullable=False, comment='Email del cliente'),
        sa.Column('cliente_telefono', sa.String(length=20), nullable=False, comment='Teléfono del cliente'),
        sa.Column('estado', postgresql.ENUM('pendiente', 'confirmada', 'pendiente_actualizacion', 'cancelada', 'completada', name='estadocita', create_type=False), nullable=False, comment='Estado de la cita'),
        sa.Column('numero_confirmacion', sa.String(length=12), nullable=False, comment='Código único de confirmación'),
        sa.Column('creado_en', sa.DateTime(timezone=True), nullable=False, comment='Fecha de creación'),
        sa.Column('actualizado_en', sa.DateTime(timezone=True), nullable=False, comment='Última actualización'),
        sa.ForeignKeyConstraint(['negocio_id'], ['negocios.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['usuario_id'], ['usuarios.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['servicio_id'], ['servicios.id'], ondelete='RESTRICT'),
        sa.ForeignKeyConstraint(['personal_id'], ['personal.id'], ondelete='RESTRICT'),
        sa.PrimaryKeyConstraint('id')
    )

    # Índices
    op.create_index('ix_citas_negocio_id', 'citas', ['negocio_id'], unique=False)
    op.create_index('ix_citas_usuario_id', 'citas', ['usuario_id'], unique=False)
    op.create_index('ix_citas_servicio_id', 'citas', ['servicio_id'], unique=False)
    op.create_index('ix_citas_personal_id', 'citas', ['personal_id'], unique=False)
    op.create_index('ix_citas_numero_confirmacion', 'citas', ['numero_confirmacion'], unique=True)

    # Índice compuesto para consultas de solapamiento (prevención de doble booking)
    op.create_index(
        'ix_citas_solapamiento',
        'citas',
        ['personal_id', 'fecha_hora_inicio', 'fecha_hora_fin', 'estado'],
        unique=False
    )

    # Índice para consultas de agenda por negocio
    op.create_index(
        'ix_citas_negocio_fecha',
        'citas',
        ['negocio_id', 'fecha_hora_inicio'],
        unique=False
    )


def downgrade() -> None:
    # Eliminar índices
    op.drop_index('ix_citas_negocio_fecha', table_name='citas')
    op.drop_index('ix_citas_solapamiento', table_name='citas')
    op.drop_index('ix_citas_numero_confirmacion', table_name='citas')
    op.drop_index('ix_citas_personal_id', table_name='citas')
    op.drop_index('ix_citas_servicio_id', table_name='citas')
    op.drop_index('ix_citas_usuario_id', table_name='citas')
    op.drop_index('ix_citas_negocio_id', table_name='citas')

    # Eliminar tabla
    op.drop_table('citas')

    # Eliminar tipo ENUM
    op.execute('DROP TYPE IF EXISTS estadocita')
