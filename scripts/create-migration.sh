#!/bin/bash
# Crea una nueva migración de Alembic con autogeneración

set -e

if [ -z "$1" ]; then
    echo "Uso: ./create-migration.sh 'descripcion de la migracion'"
    exit 1
fi

echo "Creando nueva migración: $1"
docker-compose exec backend alembic revision --autogenerate -m "$1"
echo "Migración creada exitosamente."
