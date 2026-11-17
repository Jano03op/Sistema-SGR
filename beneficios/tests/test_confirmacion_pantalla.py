"""Pantalla de confirmación del puntaje por el Delegado (T4b: S4, S7, RN-14, REQ-16).

El detalle de la inscripción es la pantalla de la confirmación: cuando la
entrega está registrada y el punto todavía no se confirmó, el Delegado de la
delegación ve un selector con los ítems **válidos** —activos y del cargo y la
delegación del Funcionario asignado— y el botón de confirmar. El POST llama al
servicio de T4a, que sigue siendo la única autoridad: el éxito redirige al
detalle con un mensaje y el rechazo vuelve con el mensaje del servicio. Una vez
confirmado, el detalle muestra el ítem, quién confirmó y cuándo, y ya no ofrece
el formulario. Sin ítems válidos el detalle explica el motivo en vez de mostrar
un selector vacío.
"""

import shutil
import tempfile
from datetime import datetime, timezone as dt_timezone

from django.test import override_settings
from django.urls import reverse
from django.utils import timezone

from actividades.models import Actividad
from beneficios import entregas
from beneficios.models import Inscripcion
from beneficios.tests.base import BaseBeneficios, crear_usuario
from cuentas.validadores import Rol
from indicadores.models import Item
from organizacion.models import Cargo

#: RUT válidos y distintos para las inscripciones de una misma prueba.
RUTS = ('12345678-5', '11111111-1', '22222222-2', '33333333-3')

#: Momento de la entrega: cualquier día; el detalle muestra la confirmación.
MOMENTO_ENTREGA = datetime(2026, 11, 20, 12, 0, tzinfo=dt_timezone.utc)


def url_detalle(inscripcion):
    return reverse('beneficios:inscripcion_detalle', args=[inscripcion.pk])


def url_confirmar(inscripcion):
    return reverse('beneficios:inscripcion_confirmar_puntaje', args=[inscripcion.pk])


class BasePantallaConfirmacion(BaseBeneficios):
    """Inscripciones entregadas y el catálogo de ítems de las dos delegaciones."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        # La confirmación guarda la constancia de la actividad derivada: el
        # archivo se escribe fuera del worktree y se borra al terminar la clase.
        carpeta = tempfile.mkdtemp()
        cls.addClassCleanup(shutil.rmtree, carpeta, ignore_errors=True)
        cls.enterClassContext(override_settings(MEDIA_ROOT=carpeta))

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.item = Item.objects.create(
            nombre='Entrega de beneficios', cargo=cls.cargo,
            delegacion=cls.delegacion)
        cls.otro_cargo = Cargo.objects.create(nombre='Otro cargo demo')
        cls.item_otro_cargo = Item.objects.create(
            nombre='Informes del cargo ajeno', cargo=cls.otro_cargo,
            delegacion=cls.delegacion)
        cls.item_otra_delegacion = Item.objects.create(
            nombre='Entrega en la delegación B', cargo=cls.cargo,
            delegacion=cls.otra_delegacion)
        cls.item_inactivo = Item.objects.create(
            nombre='Ítem retirado', cargo=cls.cargo, delegacion=cls.delegacion,
            activo=False)
        # Cargo sin ítems: el detalle debe explicar el motivo (T4b, regla 5).
        cls.cargo_sin_items = Cargo.objects.create(nombre='Cargo sin ítems demo')
        cls.funcionario_sin_items = crear_usuario(
            'sin.items@example.com', Rol.FUNCIONARIO, cls.delegacion,
            cls.cargo_sin_items)

    def _persona(self):
        self._secuencia = getattr(self, '_secuencia', 0)
        rut = RUTS[self._secuencia % len(RUTS)]
        self._secuencia += 1
        return self.crear_persona(rut=rut, nombre=f'Menor Pantalla {self._secuencia}')

    def crear_entregada(self, **cambios):
        """Inscripción con la entrega ya registrada por el Delegado."""
        cambios.setdefault('persona', self._persona())
        cambios.setdefault('funcionario_asignado', self.funcionario)
        inscripcion = Inscripcion.objects.create(**self.datos_inscripcion(**cambios))
        entregas.validar(inscripcion, actor=self.delegado)
        entregas.entregar(inscripcion, actor=self.delegado)
        return Inscripcion.objects.get(pk=inscripcion.pk)

    def crear_sin_entrega(self, **cambios):
        cambios.setdefault('persona', self._persona())
        cambios.setdefault('funcionario_asignado', self.funcionario)
        return Inscripcion.objects.create(**self.datos_inscripcion(**cambios))

    def assertSinConfirmar(self, inscripcion):
        """La confirmación rechazada no dejó actividad ni rastro en la inscripción."""
        self.assertFalse(Actividad.objects.exists())
        guardada = Inscripcion.objects.get(pk=inscripcion.pk)
        self.assertIsNone(guardada.actividad_derivada_id)
        self.assertIsNone(guardada.punto_confirmado_por_id)
        self.assertIsNone(guardada.punto_confirmado_en)
        self.assertEqual(guardada.estado, Inscripcion.Estado.ENTREGADA)


class FormularioEnElDetalleTests(BasePantallaConfirmacion):
    """Quién ve el selector y el botón, y qué ítems se ofrecen (T4b, reglas 1 y 4)."""

    def test_el_delegado_ve_el_selector_y_el_boton_con_los_items_validos(self):
        inscripcion = self.crear_entregada()
        self.client.force_login(self.delegado)

        respuesta = self.client.get(url_detalle(inscripcion))

        self.assertEqual(respuesta.status_code, 200)
        contenido = respuesta.content.decode()
        self.assertIn(url_confirmar(inscripcion), contenido)
        self.assertIn('name="item"', contenido)
        self.assertIn('Confirmar puntaje', contenido)
        self.assertIn(self.item.nombre, contenido)

    def test_el_selector_no_ofrece_items_de_otro_cargo_ni_inactivos_ni_ajenos(self):
        inscripcion = self.crear_entregada()
        self.client.force_login(self.delegado)

        respuesta = self.client.get(url_detalle(inscripcion))

        contenido = respuesta.content.decode()
        # Solo el ítem del cargo y la delegación del Funcionario asignado.
        ofrecidos = list(
            respuesta.context['form_confirmacion'].fields['item'].queryset)
        self.assertEqual(ofrecidos, [self.item])
        for nombre in (self.item_otro_cargo.nombre, self.item_inactivo.nombre,
                       self.item_otra_delegacion.nombre):
            self.assertNotIn(nombre, contenido)

    def test_el_funcionario_asignado_no_ve_el_formulario_ni_el_boton(self):
        inscripcion = self.crear_entregada()
        self.client.force_login(self.funcionario)

        respuesta = self.client.get(url_detalle(inscripcion))

        self.assertEqual(respuesta.status_code, 200)
        contenido = respuesta.content.decode()
        self.assertNotIn('name="item"', contenido)
        self.assertNotIn(url_confirmar(inscripcion), contenido)
        self.assertNotIn('Confirmar puntaje', contenido)

    def test_coordinador_y_administrador_ven_el_detalle_sin_el_formulario(self):
        inscripcion = self.crear_entregada()
        for usuario in (self.coordinador, self.administrador):
            with self.subTest(usuario=usuario):
                self.client.force_login(usuario)

                respuesta = self.client.get(url_detalle(inscripcion))

                self.assertEqual(respuesta.status_code, 200)
                contenido = respuesta.content.decode()
                self.assertIn(inscripcion.codigo, contenido)
                self.assertNotIn('name="item"', contenido)
                self.assertNotIn(url_confirmar(inscripcion), contenido)

    def test_sin_entrega_registrada_no_se_ofrece_confirmar(self):
        inscripcion = self.crear_sin_entrega()
        self.client.force_login(self.delegado)

        for _ in range(2):  # inscrita y luego validada
            with self.subTest(estado=Inscripcion.objects.get(pk=inscripcion.pk).estado):
                respuesta = self.client.get(url_detalle(inscripcion))
                contenido = respuesta.content.decode()
                self.assertEqual(respuesta.status_code, 200)
                self.assertNotIn('name="item"', contenido)
                self.assertNotIn(url_confirmar(inscripcion), contenido)
            self.client.post(reverse('beneficios:inscripcion_validar',
                                     args=[inscripcion.pk]))


class ConfirmacionPorPantallaTests(BasePantallaConfirmacion):
    """El POST confirma con el servicio existente y vuelve al detalle (reglas 2 y 3)."""

    def test_confirmacion_completa_por_pantalla(self):
        inscripcion = self.crear_entregada()
        self.client.force_login(self.delegado)
        antes = timezone.now()

        respuesta = self.client.post(
            url_confirmar(inscripcion), {'item': self.item.pk}, follow=True)

        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta.redirect_chain[-1][0], url_detalle(inscripcion))
        self.assertContains(respuesta, 'punto confirmado')
        actividad = Actividad.objects.get()
        self.assertEqual(actividad.funcionario_id, self.funcionario.pk)
        self.assertEqual(actividad.item_id, self.item.pk)
        guardada = Inscripcion.objects.get(pk=inscripcion.pk)
        self.assertEqual(guardada.actividad_derivada_id, actividad.pk)
        self.assertEqual(guardada.punto_confirmado_por_id, self.delegado.pk)
        self.assertGreaterEqual(guardada.punto_confirmado_en, antes)

    def test_el_detalle_confirmado_muestra_item_quien_y_cuando_sin_formulario(self):
        inscripcion = self.crear_entregada()
        self.client.force_login(self.delegado)
        self.client.post(url_confirmar(inscripcion), {'item': self.item.pk})
        guardada = Inscripcion.objects.get(pk=inscripcion.pk)

        respuesta = self.client.get(url_detalle(inscripcion))

        contenido = respuesta.content.decode()
        self.assertIn(self.item.nombre, contenido)
        self.assertIn(self.delegado.get_full_name(), contenido)
        self.assertIn(timezone.localtime(guardada.punto_confirmado_en)
                      .strftime('%d/%m/%Y %H:%M'), contenido)
        # Confirmado el punto, el formulario ya no se ofrece (regla 3).
        self.assertNotIn('name="item"', contenido)
        self.assertNotIn(url_confirmar(inscripcion), contenido)
        self.assertNotIn('Confirmar puntaje', contenido)

    def test_la_confirmacion_solo_se_acepta_por_post(self):
        inscripcion = self.crear_entregada()
        self.client.force_login(self.delegado)
        self.assertEqual(self.client.get(url_confirmar(inscripcion)).status_code, 405)

    def test_anonimo_va_al_login(self):
        inscripcion = self.crear_entregada()

        respuesta = self.client.post(url_confirmar(inscripcion), {'item': self.item.pk})

        self.assertEqual(respuesta.status_code, 302)
        self.assertIn('/login/', respuesta['Location'])
        self.assertSinConfirmar(inscripcion)


class PermisosDeConfirmacionTests(BasePantallaConfirmacion):
    """Los roles sin alcance no confirman ni por URL directa (regla 4)."""

    def test_el_funcionario_asignado_no_confirma_por_url_directa(self):
        inscripcion = self.crear_entregada()
        self.client.force_login(self.funcionario)

        respuesta = self.client.post(url_confirmar(inscripcion), {'item': self.item.pk})

        self.assertEqual(respuesta.status_code, 403)
        self.assertSinConfirmar(inscripcion)

    def test_el_delegado_de_otra_delegacion_recibe_403(self):
        inscripcion = self.crear_entregada()
        self.client.force_login(self.delegado_b)

        respuesta = self.client.post(url_confirmar(inscripcion), {'item': self.item.pk})

        self.assertEqual(respuesta.status_code, 403)
        self.assertSinConfirmar(inscripcion)

    def test_coordinador_y_administrador_no_confirman(self):
        inscripcion = self.crear_entregada()
        for usuario in (self.coordinador, self.administrador):
            with self.subTest(usuario=usuario):
                self.client.force_login(usuario)
                respuesta = self.client.post(
                    url_confirmar(inscripcion), {'item': self.item.pk})
                self.assertEqual(respuesta.status_code, 403)
        self.assertSinConfirmar(inscripcion)

    def test_sin_entrega_registrada_no_se_confirma_por_url_directa(self):
        inscripcion = self.crear_sin_entrega()
        self.client.force_login(self.delegado)

        respuesta = self.client.post(
            url_confirmar(inscripcion), {'item': self.item.pk}, follow=True)

        self.assertContains(
            respuesta, 'Solo se confirma el punto de un beneficio entregado.')
        self.assertFalse(Actividad.objects.exists())
        self.assertEqual(
            Inscripcion.objects.get(pk=inscripcion.pk).estado, Inscripcion.Estado.INSCRITA)

    def test_la_confirmacion_duplicada_se_rechaza_por_pantalla(self):
        inscripcion = self.crear_entregada()
        self.client.force_login(self.delegado)
        self.client.post(url_confirmar(inscripcion), {'item': self.item.pk})
        primera = Inscripcion.objects.get(pk=inscripcion.pk)

        respuesta = self.client.post(
            url_confirmar(inscripcion), {'item': self.item.pk}, follow=True)

        self.assertContains(respuesta, 'El punto de esta inscripción ya fue confirmado.')
        self.assertEqual(Actividad.objects.count(), 1)
        guardada = Inscripcion.objects.get(pk=inscripcion.pk)
        self.assertEqual(guardada.actividad_derivada_id, primera.actividad_derivada_id)
        self.assertEqual(guardada.punto_confirmado_en, primera.punto_confirmado_en)


class ItemInvalidoEnElPostTests(BasePantallaConfirmacion):
    """El POST por URL directa con un ítem no ofrecido se rechaza (regla 6)."""

    def confirmar_con(self, inscripcion, item):
        self.client.force_login(self.delegado)
        return self.client.post(url_confirmar(inscripcion), {'item': item})

    def test_item_de_otra_delegacion_se_rechaza_sin_efectos(self):
        inscripcion = self.crear_entregada()

        respuesta = self.confirmar_con(inscripcion, self.item_otra_delegacion.pk)

        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, 'ítem activo del cargo y la delegación')
        self.assertSinConfirmar(inscripcion)

    def test_item_de_otro_cargo_y_el_inactivo_tambien_se_rechazan(self):
        inscripcion = self.crear_entregada()
        for item in (self.item_otro_cargo, self.item_inactivo):
            with self.subTest(item=item.nombre):
                respuesta = self.confirmar_con(inscripcion, item.pk)
                self.assertEqual(respuesta.status_code, 200)
                self.assertContains(respuesta, 'ítem activo del cargo y la delegación')
                self.assertSinConfirmar(inscripcion)

    def test_no_se_confirma_sin_elegir_un_item(self):
        inscripcion = self.crear_entregada()

        respuesta = self.confirmar_con(inscripcion, '')

        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, 'Seleccione el ítem')
        self.assertSinConfirmar(inscripcion)

    def test_sin_funcionario_asignado_el_detalle_explica_el_motivo(self):
        inscripcion = self.crear_entregada(funcionario_asignado=None)
        self.client.force_login(self.delegado)

        respuesta = self.client.get(url_detalle(inscripcion))

        self.assertEqual(respuesta.status_code, 200)
        contenido = respuesta.content.decode()
        self.assertIn('no tiene un Funcionario asignado', contenido)
        self.assertNotIn('name="item"', contenido)
        self.assertNotIn(url_confirmar(inscripcion), contenido)
        # Por URL directa el POST tampoco confirma: se informa el mismo motivo.
        respuesta = self.client.post(
            url_confirmar(inscripcion), {'item': self.item.pk}, follow=True)
        self.assertContains(respuesta, 'no hay cargo al que asignar el ítem del punto')
        self.assertFalse(Actividad.objects.exists())

    def test_sin_items_para_el_cargo_el_detalle_explica_el_motivo(self):
        inscripcion = self.crear_entregada(
            funcionario_asignado=self.funcionario_sin_items)
        self.client.force_login(self.delegado)

        respuesta = self.client.get(url_detalle(inscripcion))

        self.assertEqual(respuesta.status_code, 200)
        contenido = respuesta.content.decode()
        self.assertIn('No hay ítems activos del cargo', contenido)
        self.assertIn(self.cargo_sin_items.nombre, contenido)
        self.assertNotIn('name="item"', contenido)
        self.assertNotIn(url_confirmar(inscripcion), contenido)


class PreservacionTests(BasePantallaConfirmacion):
    """Lo que la tarjeta nueva no cambia del detalle y de la asignación (PRESERVE)."""

    def test_la_asignacion_invalida_sigue_volviendo_al_detalle_con_su_error(self):
        inscripcion = self.crear_sin_entrega(funcionario_asignado=None)
        ajeno = crear_usuario(
            'funcionario.b@example.com', Rol.FUNCIONARIO, self.otra_delegacion,
            self.cargo)
        self.client.force_login(self.delegado)

        respuesta = self.client.post(
            reverse('beneficios:inscripcion_asignar', args=[inscripcion.pk]),
            {'funcionario': ajeno.pk})

        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, 'Funcionario activo de su delegación')
        self.assertIn('form_asignacion', respuesta.context)
        self.assertIsNone(respuesta.context['form_confirmacion'])
        self.assertIsNone(
            Inscripcion.objects.get(pk=inscripcion.pk).funcionario_asignado)

    def test_una_inscripcion_entregada_sigue_sin_acciones_de_estado(self):
        inscripcion = self.crear_entregada()
        self.client.force_login(self.delegado)

        respuesta = self.client.get(url_detalle(inscripcion))

        contenido = respuesta.content.decode()
        for url in (reverse('beneficios:inscripcion_validar', args=[inscripcion.pk]),
                    reverse('beneficios:inscripcion_entregar', args=[inscripcion.pk]),
                    reverse('beneficios:inscripcion_anular', args=[inscripcion.pk])):
            self.assertNotIn(url, contenido)
        self.assertIn('Entregada', contenido)
