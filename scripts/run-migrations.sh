#!/bin/bash
# Ejecuta las migraciones de base de datos en el contenedor backend

set -e

echo "Ejecutando migraciones de Alembic..."
docker-compose exec backend alembic upgrade head
echo "Migraciones completadas exitosamente."
