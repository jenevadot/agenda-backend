"""crear_tabla_servicio_personal

Revision ID: 005_servicio_pers
Revises: 004_servicios
Create Date: 2026-02-06

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '005_servicio_pers'
down_revision: Union[str, None] = '004_servicios'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Crear tabla de asociación servicio_personal
    op.create_table(
        'servicio_personal',
        sa.Column('servicio_id', postgresql.UUID(as_uuid=True),
                  sa.ForeignKey('servicios.id', ondelete='CASCADE'),
                  primary_key=True),
        sa.Column('personal_id', postgresql.UUID(as_uuid=True),
                  sa.ForeignKey('personal.id', ondelete='CASCADE'),
                  primary_key=True),
    )

    # Crear índices para consultas eficientes
    op.create_index(
        'ix_servicio_personal_servicio',
        'servicio_personal',
        ['servicio_id']
    )

    op.create_index(
        'ix_servicio_personal_personal',
        'servicio_personal',
        ['personal_id']
    )


def downgrade() -> None:
    # Eliminar índices
    op.drop_index('ix_servicio_personal_personal', table_name='servicio_personal')
    op.drop_index('ix_servicio_personal_servicio', table_name='servicio_personal')

    # Eliminar tabla
    op.drop_table('servicio_personal')
