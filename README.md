# Agenda Salon Backend

API REST para el sistema de agenda de salones de belleza.

## Requisitos

- Python 3.11+
- PostgreSQL 15+

## Instalacion

1. Crear entorno virtual:
```bash
python -m venv venv
source venv/bin/activate  # Linux/Mac
# o
.\venv\Scripts\activate  # Windows
```

2. Instalar dependencias:
```bash
pip install -r requirements.txt
```

3. Para desarrollo:
```bash
pip install -r requirements-dev.txt
```

4. Configurar variables de entorno:
```bash
cp .env.example .env
# Editar .env con tus valores
```

## Ejecucion

```bash
uvicorn app.main:app --reload
```

El servidor estara disponible en http://localhost:8000

## Endpoints

- `GET /health` - Verificacion de salud
- `GET /docs` - Documentacion Swagger UI
- `GET /redoc` - Documentacion ReDoc

## Pruebas

```bash
pytest
```

Con cobertura:
```bash
pytest --cov=app
```

## Migraciones

```bash
# Crear migracion
alembic revision --autogenerate -m "descripcion"

# Aplicar migraciones
alembic upgrade head

# Revertir ultima migracion
alembic downgrade -1
```

## Datos de Testing (Mock Data)

El proyecto incluye un script de seeding para poblar la base de datos con datos de prueba.

### Ejecutar Seeding

```bash
python -m app.seed
```

### Datos Creados

El script crea automáticamente:

**Usuarios:**
- Cliente: `cliente@test.com` / `Test1234`
- Dueño: `dueno@test.com` / `Test1234`

**Negocio:**
- Salón Bella Vista (slug: `salon-bella-vista`)
  - Dirección: Av. Universitaria 1801, San Miguel, Lima
  - Teléfono: 01-5551234

**Servicios:**
- Corte de Mujer (45min, S/.35.00)
- Corte de Hombre (30min, S/.25.00)
- Corte de Niño (25min, S/.20.00)

**Personal:**
- Barberos: Carlos Ramírez, Miguel Torres
- Peluqueras: María González, Ana López

**Asignaciones:**
- Carlos y Miguel → Corte de Hombre, Corte de Niño
- María y Ana → Corte de Mujer, Corte de Niño

### Características del Seeding

- ✅ **Idempotente**: Puede ejecutarse múltiples veces sin duplicar datos
- ✅ **UUIDs fijos**: Facilita el testing con IDs predecibles
- ✅ **Datos completos**: Negocio totalmente configurado y listo para probar
- ✅ **Verificación**: Detecta y omite datos existentes

Ver `TESTING_DATA.md` en la raíz del proyecto para más detalles.
