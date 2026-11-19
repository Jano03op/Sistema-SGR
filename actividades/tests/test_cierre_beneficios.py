"""Contrato compartido de la actividad que crea el cierre de beneficios (T1).

El cierre de una asignación de beneficios no estrena un circuito paralelo: la
actividad que crea el sistema es una actividad del Funcionario asignado, con su
evidencia **pendiente**, que el Delegado de la delegación aprueba con el flujo de
revisión de siempre. Tampoco cambia las reglas de dinero ni de cupo: no entra a la
agenda, no consume el cupo diario de siete registros y no puntúa —ni después de la
revisión— porque no tiene contacto ni teléfono reales. El vínculo con las metas
personales es la fase dos (L3) y no se simula aquí.

Estas pruebas viven en ``actividades`` porque lo que fijan es el contrato del
dominio compartido; las que describen la pantalla y el servicio del cierre están
en ``beneficios.tests.test_cierre_actividad``.
"""

from datetime import date
from unittest.mock import patch

from django.core.exceptions import PermissionDenied, ValidationError

from actividades.cupos import admitir
from actividades.models import (
    Actividad, CorreccionActividad, CupoDiario, Evidencia, Validacion)
from beneficios import cierres
from beneficios.models import (
    AsignacionCierre, Festividad, Inscripcion, RangoEdad, TramoRSH)
from cuentas.validadores import Rol
from indicadores.models import MetaItem
from organizacion.models import OrganizacionComunitaria, Persona

from .base import HOY, BaseActividades, crear_usuario


#: RUT válidos y distintos para las inscripciones de una misma prueba.
RUTS = ('12345678-5', '11111111-1', '22222222-2', '33333333-3', '44444444-4',
        '55555555-5')


class BaseCierreCompartido(BaseActividades):
    """El escenario de actividades más la festividad y los catálogos del alta."""

    def setUp(self):
        super().setUp()
        # La fecha del cierre y del alta es la del servidor: se fija para no
        # depender del día en que corra la prueba.
        self.enterContext(
            patch('django.utils.timezone.localdate', return_value=HOY))

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.festividad = Festividad.objects.create(
            nombre='Navidad', anio=2026, fecha_evento=date(2026, 12, 24),
            apertura_inscripcion=date(2026, 10, 1),
            cierre_inscripcion=date(2026, 12, 15))
        cls.rango = RangoEdad.objects.create(nombre='6-8', valor=6)
        cls.tramo = TramoRSH.objects.create(nombre='40%', valor=40)
        cls.agrupacion = OrganizacionComunitaria.objects.create(
            nombre='JJ.VV. Demo', delegacion=cls.delegacion)
        cls.meta = MetaItem.objects.create(
            item=cls.item, periodo=cls.periodo, peso=100, objetivo=10)
        cls.companero = crear_usuario(
            'companero.cierre@example.com', Rol.FUNCIONARIO, cls.delegacion,
            cls.cargo)

    def crear_cierre(self, **cambios):
        datos = dict(
            festividad=self.festividad, delegacion=self.delegacion,
            cargo=self.cargo, funcionario=self.funcionario, item=self.item,
            creada_por=self.delegado)
        datos.update(cambios)
        return AsignacionCierre.objects.create(**datos)

    def inscribir(self, asignacion, rut='12345678-5', nombre='Menor Demo'):
        return Inscripcion.objects.create(
            festividad=self.festividad, delegacion=self.delegacion,
            persona=Persona.objects.create(rut=rut, nombre=nombre),
            rango_edad=self.rango, genero=Inscripcion.Genero.MASCULINO,
            folio_rsh='RSH-12345', tramo_rsh=self.tramo,
            agrupacion=self.agrupacion, telefono='912345678',
            correo='quien.registra@example.com', creado_por=self.funcionario,
            asignacion_cierre=asignacion)

    def cerrar(self, cantidad=1):
        asignacion = self.crear_cierre()
        for indice in range(cantidad):
            self.inscribir(
                asignacion, rut=RUTS[indice], nombre=f'Menor {indice}')
        return asignacion, cierres.cerrar(asignacion, actor=self.delegado)


class ActividadDelCierreTests(BaseCierreCompartido):
    """La actividad nace pendiente, sin datos del menor y fuera del puntaje."""

    def test_la_actividad_del_cierre_es_una_actividad_normal_no_puntuable(self):
        _, actividad = self.cerrar(cantidad=2)

        self.assertEqual(actividad.funcionario, self.funcionario)
        self.assertEqual(actividad.item, self.item)
        self.assertEqual(actividad.origen, Actividad.Origen.BENEFICIO)
        self.assertFalse(actividad.ingresa_agenda)
        self.assertEqual(actividad.contacto, '')
        self.assertEqual(actividad.telefono, '')
        self.assertIsNone(actividad.puntuar)
        self.assertEqual(actividad.evidencia.estado, Evidencia.Estado.PENDIENTE)
        self.assertFalse(Actividad.puntuables(
            Actividad.objects.filter(pk=actividad.pk)).exists())

    def test_la_evidencia_la_aprueba_el_delegado_de_la_delegacion(self):
        _, actividad = self.cerrar()
        evidencia = actividad.evidencia

        with self.assertRaises(PermissionDenied):
            evidencia.aprobar(self.delegado_ajeno)
        self.assertEqual(
            Evidencia.objects.get(pk=evidencia.pk).estado,
            Evidencia.Estado.PENDIENTE)

        Evidencia.objects.get(pk=evidencia.pk).aprobar(self.delegado)

        self.assertEqual(
            Evidencia.objects.get(pk=evidencia.pk).estado,
            Evidencia.Estado.APROBADA)
        self.assertEqual(Validacion.objects.get().verificador, self.delegado)

    def test_la_actividad_del_cierre_sigue_sin_puntuar_aun_aprobada(self):
        _, actividad = self.cerrar()
        actividad.evidencia.aprobar(self.delegado)
        actividad.refresh_from_db()

        with self.assertRaisesMessage(
                ValidationError, 'Esta gestión está excluida del puntaje.'):
            actividad.revisar_puntaje(
                self.delegado, revision=actividad.revision_puntaje,
                tipo='ejecucion', beneficiario='otro', puntuar=True)

        self.assertFalse(Actividad.puntuables(
            Actividad.objects.filter(pk=actividad.pk)).exists())
        self.assertEqual(Actividad.aprobadas_de(
            self.funcionario, self.item, self.periodo).count(), 0)

    def test_la_actividad_del_cierre_no_consume_el_cupo_diario(self):
        self.cerrar()

        admitidos = 0
        for _ in range(7):
            with admitir(self.funcionario.pk):
                admitidos += 1

        self.assertEqual(admitidos, 7)
        self.assertEqual(
            list(CupoDiario.objects.values_list('usados', flat=True)), [7])

    def test_la_actividad_del_cierre_no_se_edita_ni_se_elimina(self):
        _, actividad = self.cerrar()

        self.assertFalse(actividad.puede_editar(self.funcionario))
        with self.assertRaises(ValidationError):
            actividad.delete()
        with self.assertRaises(ValidationError):
            CorreccionActividad.objects.create(
                actividad=actividad, actor=self.delegado, motivo='Cambio',
                foto_original=actividad.evidencia.archivo.name)

        self.assertTrue(Actividad.objects.filter(pk=actividad.pk).exists())


class ActividadNormalPreservadaTests(BaseCierreCompartido):
    """PRESERVE: la actividad normal conserva su período, su puntaje y su edición."""

    def test_una_actividad_normal_sigue_exigiendo_un_periodo_abierto(self):
        with self.assertRaisesMessage(
                ValidationError, 'La fecha debe caer dentro de un período abierto.'):
            Actividad.objects.create(
                funcionario=self.funcionario, item=self.item,
                fecha=date(2027, 1, 15), descripcion='Gestión fuera de período',
                contacto='Vecino Demo', telefono='+56912345678')

        self.assertFalse(Actividad.objects.exists())

    def test_una_actividad_normal_revisada_puntua_como_antes(self):
        actividad = self.crear_actividad()
        self.crear_evidencia(actividad).aprobar(self.delegado)
        actividad.refresh_from_db()

        actividad.revisar_puntaje(
            self.delegado, revision=actividad.revision_puntaje,
            tipo='ejecucion', beneficiario='otro', puntuar=True)

        self.assertTrue(Actividad.puntuables(
            Actividad.objects.filter(pk=actividad.pk)).exists())
        self.assertEqual(Actividad.aprobadas_de(
            self.funcionario, self.item, self.periodo).count(), 1)

    def test_una_actividad_normal_conserva_su_edicion(self):
        actividad = self.crear_actividad()

        self.assertTrue(actividad.puede_editar(self.funcionario))
        self.assertFalse(actividad.puede_editar(self.companero))
        self.assertEqual(actividad.origen, Actividad.Origen.ACTIVIDAD)
