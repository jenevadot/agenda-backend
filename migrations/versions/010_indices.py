"""Agregar índices de optimización

Revision ID: 010_indices
Revises: 009_idempotencia
Create Date: 2026-02-06
"""
from alembic import op

# revision identifiers
revision = '010_indices'
down_revision = '009_idempotencia'
branch_labels = None
depends_on = None


def upgrade():
    """
    Agrega índices de optimización para mejorar el rendimiento de consultas.

    Índices ya creados en migraciones anteriores:
    - ix_usuarios_email (único)
    - ix_negocios_slug (único)
    - ix_negocios_dueno_id
    - ix_personal_negocio_id
    - ix_servicios_negocio_id
    - ix_servicio_personal_servicio
    - ix_servicio_personal_personal
    - ix_horarios_negocio_id
    - ix_fechas_excepcion_negocio_id
    - ix_fechas_excepcion_fecha
    - ix_citas_solapamiento (compuesto)
    - ix_citas_negocio_fecha (compuesto)
    - ix_citas_usuario
    - ix_citas_confirmacion (único)
    - ix_idempotencia_clave (único)
    - ix_idempotencia_expira
    """

    # 1. Índice para búsqueda de citas por fecha (RF-DB-027)
    op.create_index(
        'ix_citas_fecha_inicio',
        'citas',
        ['fecha_hora_inicio']
    )

    # 2. Índice para filtrar citas por estado
    op.create_index(
        'ix_citas_estado',
        'citas',
        ['estado']
    )

    # 3. Índice compuesto para consultas de agenda del negocio
    op.create_index(
        'ix_citas_negocio_estado_fecha',
        'citas',
        ['negocio_id', 'estado', 'fecha_hora_inicio']
    )

    # 4. Índice parcial para horarios activos (solo indexa activos)
    # Optimiza consultas de disponibilidad
    op.execute("""
        CREATE INDEX ix_horarios_activos
        ON horarios_negocio (negocio_id, dia_semana)
        WHERE activo = true
    """)

    # 5. Índice para servicios activos por negocio
    op.execute("""
        CREATE INDEX ix_servicios_activos
        ON servicios (negocio_id)
        WHERE activo = true
    """)

    # 6. Índice para personal activo por negocio
    op.execute("""
        CREATE INDEX ix_personal_activo
        ON personal (negocio_id)
        WHERE activo = true
    """)

    # 7. Índice para búsqueda de citas confirmadas (para disponibilidad)
    # Optimiza la verificación de slots ocupados
    op.execute("""
        CREATE INDEX ix_citas_confirmadas
        ON citas (personal_id, fecha_hora_inicio, fecha_hora_fin)
        WHERE estado IN ('confirmada', 'pendiente_actualizacion')
    """)

    # 8. Índice para citas por usuario (cross-negocio)
    op.create_index(
        'ix_citas_usuario_fecha',
        'citas',
        ['usuario_id', 'fecha_hora_inicio'],
    )


def downgrade():
    """Elimina los índices de optimización."""

    # Eliminar índices parciales (requieren DROP explícito)
    op.execute("DROP INDEX IF EXISTS ix_citas_confirmadas")
    op.execute("DROP INDEX IF EXISTS ix_personal_activo")
    op.execute("DROP INDEX IF EXISTS ix_servicios_activos")
    op.execute("DROP INDEX IF EXISTS ix_horarios_activos")

    # Eliminar índices normales
    op.drop_index('ix_citas_usuario_fecha', table_name='citas')
    op.drop_index('ix_citas_negocio_estado_fecha', table_name='citas')
    op.drop_index('ix_citas_estado', table_name='citas')
    op.drop_index('ix_citas_fecha_inicio', table_name='citas')
