"""
Pruebas de integración para el flujo de reserva de citas.
Cubre: flujo completo de reserva, prevención de doble reserva, idempotencia.
"""
import pytest
import pytest_asyncio
from datetime import datetime, timedelta, time
from uuid import uuid4

from app.services.cita_service import CitaService
from app.services.disponibilidad_service import DisponibilidadService
from app.schemas.cita import CitaCrear
from app.models import (
    Usuario, RolUsuario, Negocio, Personal, Servicio,
    HorarioNegocio, EstadoCita
)
from app.models.servicio_personal import servicio_personal
from app.utils.tiempo import ahora_lima
from app.excepciones import ErrorConflicto


@pytest_asyncio.fixture
async def setup_negocio_completo(db_session):
    """Crea un negocio completo con servicio, personal y horarios para pruebas."""

    # Crear usuario dueño
    dueno = Usuario(
        email="dueno@test.com",
        contrasena_hash="$2b$12$test",  # Hash dummy
        nombre_completo="Dueño Test",
        telefono="987654321",
        rol=RolUsuario.DUENO_NEGOCIO
    )
    db_session.add(dueno)
    await db_session.flush()

    # Crear usuario cliente
    cliente = Usuario(
        email="cliente@test.com",
        contrasena_hash="$2b$12$test",
        nombre_completo="Cliente Test",
        telefono="987654322",
        rol=RolUsuario.CLIENTE
    )
    db_session.add(cliente)
    await db_session.flush()

    # Crear negocio
    negocio = Negocio(
        dueno_id=dueno.id,
        nombre="Salón Test",
        slug="salon-test"
    )
    db_session.add(negocio)
    await db_session.flush()

    # Crear personal
    personal = Personal(
        negocio_id=negocio.id,
        nombre="Estilista Test",
        email="estilista@test.com"
    )
    db_session.add(personal)
    await db_session.flush()

    # Crear servicio
    servicio = Servicio(
        negocio_id=negocio.id,
        nombre="Corte de Cabello",
        duracion_minutos=30,
        precio_pen=50.00
    )
    db_session.add(servicio)
    await db_session.flush()

    # Asignar personal a servicio
    await db_session.execute(
        servicio_personal.insert().values(
            servicio_id=servicio.id,
            personal_id=personal.id
        )
    )

    # Crear horarios (Lunes a Viernes, 9:00-18:00)
    for dia in range(5):  # 0-4 = Lun-Vie
        horario = HorarioNegocio(
            negocio_id=negocio.id,
            dia_semana=dia,
            hora_apertura=time(9, 0),
            hora_cierre=time(18, 0)
        )
        db_session.add(horario)

    await db_session.commit()

    return {
        "dueno": dueno,
        "cliente": cliente,
        "negocio": negocio,
        "personal": personal,
        "servicio": servicio
    }


def _obtener_proximo_dia_laboral():
    """Obtiene el próximo día laboral (Lunes-Viernes)."""
    fecha = ahora_lima() + timedelta(days=1)
    while fecha.weekday() > 4:  # Saltar fin de semana
        fecha += timedelta(days=1)
    return fecha


class TestFlujoReservaCompleto:
    """Pruebas para el flujo completo de reserva."""

    @pytest.mark.asyncio
    async def test_reserva_exitosa(self, db_session, setup_negocio_completo):
        """Verifica que una reserva se crea correctamente."""
        data = setup_negocio_completo
        service = CitaService(db_session)

        # Encontrar próximo día laboral
        fecha = _obtener_proximo_dia_laboral()
        fecha_hora = fecha.replace(hour=10, minute=0, second=0, microsecond=0)

        datos_cita = CitaCrear(
            servicio_id=data["servicio"].id,
            personal_id=data["personal"].id,
            fecha_hora_cita=fecha_hora,
            cliente_nombre="Cliente Test",
            cliente_email="cliente@test.com",
            cliente_telefono="987654321"
        )

        cita, status = await service.crear_cita(
            negocio_id=data["negocio"].id,
            datos=datos_cita,
            clave_idempotencia=str(uuid4()),
            usuario_id=data["cliente"].id
        )

        assert cita.numero_confirmacion is not None
        assert len(cita.numero_confirmacion) == 12
        assert cita.estado == "confirmada"
        assert status == 201

    @pytest.mark.asyncio
    async def test_reserva_asigna_personal_automatico(self, db_session, setup_negocio_completo):
        """Verifica asignación automática de personal si no se especifica."""
        data = setup_negocio_completo
        service = CitaService(db_session)

        fecha = _obtener_proximo_dia_laboral()
        fecha_hora = fecha.replace(hour=11, minute=0, second=0, microsecond=0)

        # No especificar personal_id
        datos_cita = CitaCrear(
            servicio_id=data["servicio"].id,
            personal_id=None,  # Asignación automática
            fecha_hora_cita=fecha_hora,
            cliente_nombre="Cliente Auto",
            cliente_email="auto@test.com",
            cliente_telefono="987654323"
        )

        cita, _ = await service.crear_cita(
            negocio_id=data["negocio"].id,
            datos=datos_cita,
            clave_idempotencia=str(uuid4()),
            usuario_id=data["cliente"].id
        )

        # Debe haberse asignado el personal disponible
        assert cita.personal.id == data["personal"].id


class TestPrevencionDobleReserva:
    """Pruebas para prevención de doble reserva."""

    @pytest.mark.asyncio
    async def test_misma_idempotencia_retorna_cacheado(self, db_session, setup_negocio_completo):
        """Verifica que la misma clave de idempotencia retorna el mismo resultado."""
        data = setup_negocio_completo
        service = CitaService(db_session)

        fecha = _obtener_proximo_dia_laboral()
        fecha_hora = fecha.replace(hour=14, minute=0, second=0, microsecond=0)

        datos_cita = CitaCrear(
            servicio_id=data["servicio"].id,
            personal_id=data["personal"].id,
            fecha_hora_cita=fecha_hora,
            cliente_nombre="Cliente Idempotencia",
            cliente_email="idemp@test.com",
            cliente_telefono="987654324"
        )

        clave = str(uuid4())

        # Primera llamada
        cita1, _ = await service.crear_cita(
            negocio_id=data["negocio"].id,
            datos=datos_cita,
            clave_idempotencia=clave,
            usuario_id=data["cliente"].id
        )

        # Segunda llamada con misma clave
        cita2, _ = await service.crear_cita(
            negocio_id=data["negocio"].id,
            datos=datos_cita,
            clave_idempotencia=clave,
            usuario_id=data["cliente"].id
        )

        # Deben retornar el mismo resultado
        assert cita1.numero_confirmacion == cita2.numero_confirmacion
        assert cita1.id == cita2.id

    @pytest.mark.asyncio
    async def test_slot_ocupado_retorna_conflicto(self, db_session, setup_negocio_completo):
        """Verifica que no se puede reservar un slot ya ocupado."""
        data = setup_negocio_completo
        service = CitaService(db_session)

        fecha = _obtener_proximo_dia_laboral()
        fecha_hora = fecha.replace(hour=15, minute=0, second=0, microsecond=0)

        datos_cita = CitaCrear(
            servicio_id=data["servicio"].id,
            personal_id=data["personal"].id,
            fecha_hora_cita=fecha_hora,
            cliente_nombre="Cliente 1",
            cliente_email="cliente1@test.com",
            cliente_telefono="987654325"
        )

        # Primera reserva exitosa
        await service.crear_cita(
            negocio_id=data["negocio"].id,
            datos=datos_cita,
            clave_idempotencia=str(uuid4()),
            usuario_id=data["cliente"].id
        )

        # Segunda reserva al mismo horario debe fallar
        datos_cita2 = CitaCrear(
            servicio_id=data["servicio"].id,
            personal_id=data["personal"].id,
            fecha_hora_cita=fecha_hora,
            cliente_nombre="Cliente 2",
            cliente_email="cliente2@test.com",
            cliente_telefono="987654326"
        )

        with pytest.raises(ErrorConflicto) as exc_info:
            await service.crear_cita(
                negocio_id=data["negocio"].id,
                datos=datos_cita2,
                clave_idempotencia=str(uuid4()),
                usuario_id=data["cliente"].id
            )

        assert "disponible" in exc_info.value.mensaje.lower()


class TestGestionCitas:
    """Pruebas para gestión de citas existentes."""

    @pytest.mark.asyncio
    async def test_cancelar_cita(self, db_session, setup_negocio_completo):
        """Verifica cancelación de cita."""
        data = setup_negocio_completo
        service = CitaService(db_session)

        fecha = _obtener_proximo_dia_laboral()
        fecha_hora = fecha.replace(hour=16, minute=0, second=0, microsecond=0)

        # Crear cita
        datos_cita = CitaCrear(
            servicio_id=data["servicio"].id,
            personal_id=data["personal"].id,
            fecha_hora_cita=fecha_hora,
            cliente_nombre="Cliente Cancelar",
            cliente_email="cancelar@test.com",
            cliente_telefono="987654327"
        )

        cita_creada, _ = await service.crear_cita(
            negocio_id=data["negocio"].id,
            datos=datos_cita,
            clave_idempotencia=str(uuid4()),
            usuario_id=data["cliente"].id
        )

        # Cancelar
        cita_cancelada = await service.cancelar_cita_con_validacion(
            cita_id=cita_creada.id,
            negocio_id=data["negocio"].id,
            usuario_id=data["cliente"].id,
            es_dueno=False
        )

        assert cita_cancelada.estado == EstadoCita.CANCELADA

    @pytest.mark.asyncio
    async def test_listar_citas_usuario(self, db_session, setup_negocio_completo):
        """Verifica listado de citas del usuario."""
        data = setup_negocio_completo
        service = CitaService(db_session)

        fecha = _obtener_proximo_dia_laboral()

        # Crear varias citas
        for hora in [9, 10, 11]:
            fecha_hora = fecha.replace(hour=hora, minute=0, second=0, microsecond=0)
            datos_cita = CitaCrear(
                servicio_id=data["servicio"].id,
                personal_id=data["personal"].id,
                fecha_hora_cita=fecha_hora,
                cliente_nombre=f"Cliente {hora}",
                cliente_email=f"cliente{hora}@test.com",
                cliente_telefono=f"98765432{hora}"
            )
            await service.crear_cita(
                negocio_id=data["negocio"].id,
                datos=datos_cita,
                clave_idempotencia=str(uuid4()),
                usuario_id=data["cliente"].id
            )

        # Listar citas
        citas, total = await service.listar_citas_usuario(
            usuario_id=data["cliente"].id
        )

        assert total == 3
        assert len(citas) == 3


class TestEdicionCitas:
    """Pruebas para el flujo de edición de citas."""

    @pytest.mark.asyncio
    async def test_flujo_edicion_completo(self, db_session, setup_negocio_completo):
        """Verifica flujo completo de edición: iniciar, confirmar."""
        data = setup_negocio_completo
        service = CitaService(db_session)

        fecha = _obtener_proximo_dia_laboral()
        fecha_hora_original = fecha.replace(hour=12, minute=0, second=0, microsecond=0)
        fecha_hora_nueva = fecha.replace(hour=13, minute=0, second=0, microsecond=0)

        # Crear cita
        datos_cita = CitaCrear(
            servicio_id=data["servicio"].id,
            personal_id=data["personal"].id,
            fecha_hora_cita=fecha_hora_original,
            cliente_nombre="Cliente Editar",
            cliente_email="editar@test.com",
            cliente_telefono="987654328"
        )

        cita, _ = await service.crear_cita(
            negocio_id=data["negocio"].id,
            datos=datos_cita,
            clave_idempotencia=str(uuid4()),
            usuario_id=data["cliente"].id
        )

        # Iniciar edición
        cita_en_edicion = await service.iniciar_edicion(
            cita_id=cita.id,
            negocio_id=data["negocio"].id,
            usuario_id=data["cliente"].id,
            nueva_fecha_hora=fecha_hora_nueva.isoformat()
        )

        assert cita_en_edicion.estado == EstadoCita.PENDIENTE_ACTUALIZACION

        # Confirmar edición
        cita_editada = await service.confirmar_edicion(
            cita_id=cita.id,
            negocio_id=data["negocio"].id,
            usuario_id=data["cliente"].id,
            nueva_fecha_hora=fecha_hora_nueva.isoformat()
        )

        assert cita_editada.estado == EstadoCita.CONFIRMADA
        assert cita_editada.fecha_hora_inicio.hour == 13

    @pytest.mark.asyncio
    async def test_cancelar_edicion(self, db_session, setup_negocio_completo):
        """Verifica cancelación del proceso de edición."""
        data = setup_negocio_completo
        service = CitaService(db_session)

        fecha = _obtener_proximo_dia_laboral()
        fecha_hora = fecha.replace(hour=17, minute=0, second=0, microsecond=0)
        fecha_hora_nueva = fecha.replace(hour=17, minute=30, second=0, microsecond=0)

        # Crear y iniciar edición
        datos_cita = CitaCrear(
            servicio_id=data["servicio"].id,
            personal_id=data["personal"].id,
            fecha_hora_cita=fecha_hora,
            cliente_nombre="Cliente Cancelar Edicion",
            cliente_email="cancelar.edicion@test.com",
            cliente_telefono="987654329"
        )

        cita, _ = await service.crear_cita(
            negocio_id=data["negocio"].id,
            datos=datos_cita,
            clave_idempotencia=str(uuid4()),
            usuario_id=data["cliente"].id
        )

        await service.iniciar_edicion(
            cita_id=cita.id,
            negocio_id=data["negocio"].id,
            usuario_id=data["cliente"].id,
            nueva_fecha_hora=fecha_hora_nueva.isoformat()
        )

        # Cancelar edición
        cita_revertida = await service.cancelar_edicion(
            cita_id=cita.id,
            negocio_id=data["negocio"].id,
            usuario_id=data["cliente"].id
        )

        assert cita_revertida.estado == EstadoCita.CONFIRMADA
        # Hora original se mantiene
        assert cita_revertida.fecha_hora_inicio.hour == 17
        assert cita_revertida.fecha_hora_inicio.minute == 0
