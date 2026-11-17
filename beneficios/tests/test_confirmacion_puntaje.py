"""Confirmación del puntaje por el Delegado (T4a: S4, S7, RN-14, RN-15, RN-20, RN-22).

La confirmación del Delegado deriva una ``actividades.Actividad`` marcada con
``origen='beneficio'`` a nombre del Funcionario asignado, con la constancia
aprobada que exige ``Actividad.puntuables``. El aporte se lee con las mismas
funciones que usa la agenda; estas pruebas nunca escriben en ``agenda``.
"""

import shutil
import tempfile
from datetime import date, datetime, timezone as dt_timezone
from unittest.mock import patch

from django.core.exceptions import PermissionDenied, ValidationError
from django.test import override_settings

from actividades.models import Actividad, CupoDiario, Evidencia, Validacion
from agenda.cumplimiento import TOPE_ITEM, cumplimiento_item
from cuentas.validadores import Rol
from beneficios import entregas
from beneficios.models import Inscripcion
from beneficios.puntajes import confirmar_puntaje
from beneficios.tests.base import HOY, BaseBeneficios, crear_usuario
from indicadores.models import Item, MetaItem, Periodo
from organizacion.models import Cargo, Persona, RegistroAuditoria

#: RUT válidos y distintos para las inscripciones de una misma prueba.
RUTS = ('12345678-5', '11111111-1', '22222222-2', '33333333-3', '44444444-4')

#: Momento de la entrega: dentro del período abierto de la prueba.
MOMENTO_ENTREGA = datetime(2026, 11, 20, 12, 0, tzinfo=dt_timezone.utc)


class BaseConfirmacion(BaseBeneficios):
    """Además del escenario de beneficios: pautas, ítems y un segundo Funcionario."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        carpeta = tempfile.mkdtemp()
        cls.addClassCleanup(shutil.rmtree, carpeta, ignore_errors=True)
        cls.enterClassContext(override_settings(MEDIA_ROOT=carpeta))

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.periodo = Periodo.objects.create(
            nombre='Trimestre demo', fecha_inicio=date(2026, 9, 1),
            fecha_fin=date(2026, 12, 31), abierto=True)
        cls.item = Item.objects.create(
            nombre='Entrega de beneficios', cargo=cls.cargo, delegacion=cls.delegacion)
        cls.item_sin_meta = Item.objects.create(
            nombre='Ítem sin meta', cargo=cls.cargo, delegacion=cls.delegacion)
        cls.item_otra_delegacion = Item.objects.create(
            nombre='Entrega en B', cargo=cls.cargo, delegacion=cls.otra_delegacion)
        cls.otro_cargo = Cargo.objects.create(nombre='Otro cargo demo')
        cls.item_otro_cargo = Item.objects.create(
            nombre='Informes', cargo=cls.otro_cargo, delegacion=cls.delegacion)
        cls.item_inactivo = Item.objects.create(
            nombre='Ítem retirado', cargo=cls.cargo, delegacion=cls.delegacion,
            activo=False)
        cls.meta = MetaItem.objects.create(
            item=cls.item, periodo=cls.periodo, peso=100, objetivo=10)
        cls.companero = crear_usuario(
            'companero@example.com', Rol.FUNCIONARIO, cls.delegacion, cls.cargo)

    def _persona(self):
        """Persona nueva por inscripción: el RUT es único por festividad."""
        self._secuencia = getattr(self, '_secuencia', 0)
        rut = RUTS[self._secuencia % len(RUTS)]
        self._secuencia += 1
        return Persona.objects.create(rut=rut, nombre=f'Menor Demo {self._secuencia}')

    def crear_inscripcion_entregada(self, *, momento=MOMENTO_ENTREGA, **cambios):
        """Inscripción entregada por el Delegado, con la fecha de entrega fijada."""
        inscripcion = self.crear_inscripcion_sin_entrega(**cambios)
        with patch('django.utils.timezone.now', return_value=momento):
            entregas.validar(inscripcion, actor=self.delegado)
            entregas.entregar(inscripcion, actor=self.delegado)
        return Inscripcion.objects.get(pk=inscripcion.pk)

    def crear_inscripcion_sin_entrega(self, **cambios):
        # La persona se fija antes de armar los datos: el RUT es único por festividad.
        cambios.setdefault('persona', self._persona())
        cambios.setdefault('funcionario_asignado', self.funcionario)
        return Inscripcion.objects.create(**self.datos_inscripcion(**cambios))

    def avance(self, funcionario=None):
        return Actividad.aprobadas_de(
            funcionario or self.funcionario, self.item, self.periodo).count()

    def confirmaciones(self):
        return RegistroAuditoria.objects.filter(
            modelo='inscripcion',
            detalle__origen='beneficios.confirmacion_puntaje')


class ConfirmacionRechazadaTests(BaseConfirmacion):
    """Nada se escribe cuando la confirmación no está permitida."""

    def assertSinEfectos(self, inscripcion):
        self.assertEqual(Actividad.objects.count(), 0)
        self.assertEqual(Evidencia.objects.count(), 0)
        self.assertEqual(self.confirmaciones().count(), 0)
        guardada = Inscripcion.objects.get(pk=inscripcion.pk)
        self.assertIsNone(guardada.actividad_derivada_id)
        self.assertIsNone(guardada.punto_confirmado_por_id)
        self.assertIsNone(guardada.punto_confirmado_en)
        self.assertEqual(guardada.estado, Inscripcion.Estado.ENTREGADA)

    def test_sin_entrega_registrada_se_rechaza(self):
        inscripcion = self.crear_inscripcion_sin_entrega()
        with self.assertRaisesMessage(
                ValidationError, 'Solo se confirma el punto de un beneficio entregado.'):
            confirmar_puntaje(inscripcion, self.item, self.delegado)
        self.assertFalse(Actividad.objects.exists())
        guardada = Inscripcion.objects.get(pk=inscripcion.pk)
        self.assertIsNone(guardada.actividad_derivada_id)
        self.assertEqual(guardada.estado, Inscripcion.Estado.INSCRITA)

    def test_inscripcion_anulada_se_rechaza(self):
        inscripcion = self.crear_inscripcion_sin_entrega()
        entregas.anular(inscripcion, actor=self.delegado)
        with self.assertRaises(ValidationError):
            confirmar_puntaje(inscripcion, self.item, self.delegado)
        self.assertFalse(Actividad.objects.exists())

    def test_el_funcionario_asignado_no_confirma(self):
        inscripcion = self.crear_inscripcion_entregada()
        with self.assertRaises(PermissionDenied):
            confirmar_puntaje(inscripcion, self.item, self.funcionario)
        self.assertSinEfectos(inscripcion)

    def test_otros_roles_no_confirman(self):
        inscripcion = self.crear_inscripcion_entregada()
        for actor in (self.coordinador, self.administrador):
            with self.subTest(rol=actor.rol), self.assertRaises(PermissionDenied):
                confirmar_puntaje(inscripcion, self.item, actor)
        self.assertSinEfectos(inscripcion)

    def test_el_delegado_de_otra_delegacion_no_confirma(self):
        inscripcion = self.crear_inscripcion_entregada()
        with self.assertRaises(PermissionDenied):
            confirmar_puntaje(inscripcion, self.item, self.delegado_b)
        self.assertSinEfectos(inscripcion)

    def test_item_de_otra_delegacion_se_rechaza(self):
        inscripcion = self.crear_inscripcion_entregada()
        with self.assertRaisesMessage(
                ValidationError,
                'El ítem no corresponde al cargo y delegación del funcionario asignado.'):
            confirmar_puntaje(inscripcion, self.item_otra_delegacion, self.delegado)
        self.assertSinEfectos(inscripcion)

    def test_item_de_otro_cargo_se_rechaza(self):
        inscripcion = self.crear_inscripcion_entregada()
        with self.assertRaisesMessage(
                ValidationError,
                'El ítem no corresponde al cargo y delegación del funcionario asignado.'):
            confirmar_puntaje(inscripcion, self.item_otro_cargo, self.delegado)
        self.assertSinEfectos(inscripcion)

    def test_item_inactivo_se_rechaza(self):
        inscripcion = self.crear_inscripcion_entregada()
        with self.assertRaisesMessage(ValidationError, 'El ítem está inactivo.'):
            confirmar_puntaje(inscripcion, self.item_inactivo, self.delegado)
        self.assertSinEfectos(inscripcion)

    def test_inscripcion_sin_funcionario_asignado_se_rechaza(self):
        inscripcion = self.crear_inscripcion_entregada(funcionario_asignado=None)
        with self.assertRaisesMessage(
                ValidationError, 'La inscripción no tiene un Funcionario asignado.'):
            confirmar_puntaje(inscripcion, self.item, self.delegado)
        self.assertSinEfectos(inscripcion)


class ConfirmacionEfectivaTests(BaseConfirmacion):
    """La confirmación deriva la actividad, la constancia y la auditoría."""

    def test_deriva_la_actividad_del_funcionario_asignado(self):
        inscripcion = self.crear_inscripcion_entregada()
        actividad = confirmar_puntaje(inscripcion, self.item, self.delegado)
        self.assertEqual(actividad.funcionario_id, self.funcionario.pk)
        self.assertEqual(actividad.item_id, self.item.pk)
        self.assertEqual(actividad.origen, Actividad.Origen.BENEFICIO)
        self.assertEqual(actividad.fecha, date(2026, 11, 20))
        self.assertFalse(actividad.ingresa_agenda)
        self.assertEqual(actividad.codigo, f'ACT-2026-{actividad.pk:06d}')
        guardada = Inscripcion.objects.get(pk=inscripcion.pk)
        self.assertEqual(guardada.actividad_derivada_id, actividad.pk)
        self.assertEqual(guardada.punto_confirmado_por_id, self.delegado.pk)
        self.assertIsNotNone(guardada.punto_confirmado_en)
        self.assertTrue(guardada.tiene_punto_confirmado())

    def test_no_copia_datos_del_menor_a_la_actividad(self):
        inscripcion = self.crear_inscripcion_entregada()
        actividad = confirmar_puntaje(inscripcion, self.item, self.delegado)
        for texto in (inscripcion.persona.nombre, inscripcion.telefono,
                      inscripcion.folio_rsh, inscripcion.correo):
            self.assertNotIn(texto, actividad.descripcion)
            self.assertNotIn(texto, actividad.contacto)
        self.assertNotIn(inscripcion.persona.rut, actividad.descripcion)
        self.assertIn(inscripcion.codigo, actividad.descripcion)

    def test_la_confirmacion_es_la_aprobacion_de_la_constancia(self):
        inscripcion = self.crear_inscripcion_entregada()
        actividad = confirmar_puntaje(inscripcion, self.item, self.delegado)
        evidencia = Evidencia.objects.get(actividad=actividad)
        self.assertEqual(evidencia.estado, Evidencia.Estado.APROBADA)
        self.assertEqual(evidencia.validador_id, self.delegado.pk)
        self.assertIsNotNone(evidencia.validada_en)
        validacion = Validacion.objects.get(evidencia=evidencia)
        self.assertEqual(validacion.verificador_id, self.delegado.pk)
        self.assertEqual(validacion.resultado, Evidencia.Estado.APROBADA)
        # Sin la constancia aprobada la actividad no entraría en el cálculo de la meta.
        self.assertTrue(Actividad.puntuables(Actividad.objects.filter(pk=actividad.pk)).exists())

    def test_registra_la_auditoria_de_la_confirmacion(self):
        inscripcion = self.crear_inscripcion_entregada()
        actividad = confirmar_puntaje(inscripcion, self.item, self.delegado)
        registro = self.confirmaciones().get()
        self.assertEqual(registro.objeto_id, inscripcion.pk)
        self.assertEqual(registro.actor_id, self.delegado.pk)
        self.assertEqual(registro.accion, RegistroAuditoria.Accion.MODIFICACION)
        self.assertEqual(registro.detalle['actividad'], actividad.codigo)
        self.assertEqual(registro.detalle['item'], self.item.pk)
        # La pantalla de detalle la muestra con el mecanismo de T3b.
        renderizadas = list(entregas.auditorias_de(inscripcion))
        self.assertIn('Puntaje confirmado', [r.estado_nuevo for r in renderizadas])


class AporteTests(BaseConfirmacion):
    """El punto acredita al asignado, respeta el tope y no consume cupo diario."""

    def test_suma_al_asignado_y_no_a_otro_funcionario(self):
        inscripcion = self.crear_inscripcion_entregada()
        self.assertEqual(self.avance(), 0)
        confirmar_puntaje(inscripcion, self.item, self.delegado)
        self.assertEqual(self.avance(), 1)
        self.assertEqual(self.avance(self.companero), 0)
        self.assertEqual(Actividad.objects.get().funcionario_id, self.funcionario.pk)

    def test_acredita_al_asignado_aunque_el_delegado_registre_la_entrega(self):
        # RN-22: quien registra la entrega no cambia el destinatario del punto.
        inscripcion = self.crear_inscripcion_entregada()
        self.assertEqual(inscripcion.entregado_por_id, self.delegado.pk)
        confirmar_puntaje(inscripcion, self.item, self.delegado)
        self.assertEqual(self.avance(self.funcionario), 1)
        self.assertEqual(self.avance(self.delegado), 0)

    def test_el_tope_del_120_por_ciento_se_respeta(self):
        self.meta.objetivo = 1
        self.meta.save()
        for _ in range(2):
            confirmar_puntaje(
                self.crear_inscripcion_entregada(), self.item, self.delegado)
        self.assertEqual(self.avance(), 2)
        porcentaje, aporte = cumplimiento_item(100, 1, 2)
        self.assertEqual(porcentaje, TOPE_ITEM)
        self.assertEqual(aporte, TOPE_ITEM)

    def test_no_consume_cupo_diario(self):
        CupoDiario.objects.create(funcionario=self.funcionario, dia=HOY, usados=7)
        inscripcion = self.crear_inscripcion_entregada()
        confirmar_puntaje(inscripcion, self.item, self.delegado)
        self.assertEqual(
            list(CupoDiario.objects.values_list('funcionario_id', 'dia', 'usados')),
            [(self.funcionario.pk, HOY, 7)])
        self.assertFalse(Actividad.objects.get().ingresa_agenda)


class DobleConteoTests(BaseConfirmacion):
    """Una inscripción se confirma una sola vez y su actividad queda bloqueada."""

    def test_doble_confirmacion_rechazada(self):
        inscripcion = self.crear_inscripcion_entregada()
        actividad = confirmar_puntaje(inscripcion, self.item, self.delegado)
        with self.assertRaisesMessage(
                ValidationError, 'El punto de esta inscripción ya fue confirmado.'):
            confirmar_puntaje(inscripcion, self.item, self.delegado)
        self.assertEqual(Actividad.objects.count(), 1)
        self.assertEqual(self.confirmaciones().count(), 1)
        self.assertEqual(
            Inscripcion.objects.get(pk=inscripcion.pk).actividad_derivada_id,
            actividad.pk)

    def test_origen_inmutable(self):
        inscripcion = self.crear_inscripcion_entregada()
        actividad = confirmar_puntaje(inscripcion, self.item, self.delegado)
        actividad.origen = Actividad.Origen.ACTIVIDAD
        with self.assertRaisesMessage(
                ValidationError, 'El origen no se puede modificar.'):
            actividad.save()
        self.assertEqual(
            Actividad.objects.get(pk=actividad.pk).origen, Actividad.Origen.BENEFICIO)

    def test_actividad_derivada_no_se_edita_ni_se_elimina(self):
        inscripcion = self.crear_inscripcion_entregada()
        actividad = confirmar_puntaje(inscripcion, self.item, self.delegado)
        self.assertFalse(actividad.puede_editar(self.funcionario))
        self.assertFalse(actividad.puede_editar(self.delegado))
        with self.assertRaisesMessage(
                ValidationError,
                'La actividad derivada de un beneficio no se puede eliminar.'):
            actividad.delete()
        self.assertTrue(Actividad.objects.filter(pk=actividad.pk).exists())


class FechaSinMetaTests(BaseConfirmacion):
    """La actividad se crea igual cuando la fecha de la entrega no aporta."""

    def test_item_sin_meta_se_crea_y_no_aporta(self):
        inscripcion = self.crear_inscripcion_entregada()
        actividad = confirmar_puntaje(inscripcion, self.item_sin_meta, self.delegado)
        self.assertEqual(actividad.fecha, date(2026, 11, 20))
        self.assertFalse(Actividad.puntuables(
            Actividad.objects.filter(pk=actividad.pk)).exists())
        self.assertEqual(Actividad.aprobadas_de(
            self.funcionario, self.item_sin_meta, self.periodo).count(), 0)

    def test_fecha_fuera_de_todo_periodo_se_crea_y_no_aporta(self):
        # RN-14: el puntaje depende de la confirmación, no de que exista un período.
        # La entrega ocurre después del cierre del período: la actividad queda como
        # constancia y no suma porque no hay meta para esa fecha.
        fuera = datetime(2027, 1, 15, 12, 0, tzinfo=dt_timezone.utc)
        inscripcion = self.crear_inscripcion_entregada(momento=fuera)
        actividad = confirmar_puntaje(inscripcion, self.item, self.delegado)
        self.assertEqual(actividad.fecha, date(2027, 1, 15))
        self.assertFalse(Actividad.puntuables(
            Actividad.objects.filter(pk=actividad.pk)).exists())
        self.assertEqual(Actividad.aprobadas_de(
            self.funcionario, self.item, self.periodo).count(), 0)

    def test_entrega_de_otro_dia_usa_la_fecha_de_la_entrega(self):
        momento = datetime(2026, 12, 1, 12, 0, tzinfo=dt_timezone.utc)
        inscripcion = self.crear_inscripcion_entregada(momento=momento)
        actividad = confirmar_puntaje(inscripcion, self.item, self.delegado)
        self.assertEqual(actividad.fecha, date(2026, 12, 1))


class PreservacionTests(BaseConfirmacion):
    """Lo que la confirmación no cambia para las actividades normales."""

    def test_actividad_normal_sigue_exigiendo_un_periodo_abierto(self):
        with self.assertRaisesMessage(
                ValidationError, 'La fecha debe caer dentro de un período abierto.'):
            Actividad.objects.create(
                funcionario=self.funcionario, item=self.item, fecha=date(2027, 1, 15),
                descripcion='Gestión fuera de período', contacto='Vecino Demo',
                telefono='+56912345678')
        self.assertFalse(Actividad.objects.exists())

    def test_actividad_normal_conserva_su_origen_y_su_edicion(self):
        # Una actividad registrada ya no se puede borrar (CambioActividad la
        # protege); lo que la confirmación no cambia es su origen ni su edición.
        actividad = Actividad.objects.create(
            funcionario=self.funcionario, item=self.item, fecha=date(2026, 11, 20),
            descripcion='Gestión normal', contacto='Vecino Demo',
            telefono='+56912345678')
        self.assertEqual(actividad.origen, Actividad.Origen.ACTIVIDAD)
        self.assertTrue(actividad.puede_editar(self.funcionario))
        self.assertFalse(actividad.puede_editar(self.companero))
