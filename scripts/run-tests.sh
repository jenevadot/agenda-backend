#!/bin/bash
# Ejecuta las pruebas en el contenedor backend

set -e

echo "Ejecutando pruebas..."
docker-compose exec backend pytest tests/ -v --cov=app --cov-report=term-missing
echo "Pruebas completadas."
