"""Read-only Tubo is not authority to open or change a peer's records."""
from html.parser import HTMLParser
from unittest.mock import patch

from django.db import connection
from django.test import override_settings
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from actividades.models import Actividad, Solicitud
from actividades.tests.base import BaseActividades, HOY, crear_usuario, imagen_png
from cuentas.validadores import Rol
from organizacion.models import Cargo


class Tags(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.tags = []
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))


@override_settings(PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])
class TuboDelegacionTests(BaseActividades):
    def setUp(self):
        self.enterContext(patch('django.utils.timezone.localdate', return_value=HOY))
        self.par = crear_usuario('par-tubo@example.test', Rol.FUNCIONARIO, self.delegacion, self.cargo)
        self.otro = crear_usuario('otro-tubo@example.test', Rol.FUNCIONARIO, self.delegacion, self.otro_cargo)
        self.ajeno = crear_usuario('ajeno-tubo@example.test', Rol.FUNCIONARIO, self.otra_delegacion, self.cargo)
        self.peer = self.solicitud(self.par, self.item, 'Contacto colega', 'Junta colega')
        self.other = self.solicitud(self.otro, self.item_otro_cargo, 'Contacto otro cargo')
        self.foreign = self.solicitud(self.ajeno, self.item_otra_delegacion, 'Contacto ajeno')
        self.act = self.crear_actividad(funcionario=self.par, ingresa_agenda=True,
                                        contacto='Contacto histórico colega', accion='Nota privada colega')
        self.evidencia = self.crear_evidencia(self.act)
        self.crear_actividad(funcionario=self.otro, item=self.item_otro_cargo, ingresa_agenda=True,
                             contacto='Histórico otro cargo')
        self.crear_actividad(funcionario=self.ajeno, item=self.item_otra_delegacion, ingresa_agenda=True,
                             contacto='Histórico ajeno')
        self.client.force_login(self.funcionario)

    def solicitud(self, persona, item, contacto, junta=''):
        return Solicitud.objects.create(funcionario=persona, creador=persona, item=item,
            descripcion='Trabajo ' + contacto, contacto=contacto, telefono='+56955555555',
            junta_vecinos=junta, fecha_limite=HOY, dependencia='Dependencia privada', foto=imagen_png())

    def abrir(self, **params):
        return self.client.get(reverse('agenda:tubo'), params)

    def test_cargo_propio_sin_items_muestra_listado_vacio(self):
        cargo = Cargo.objects.create(nombre='Cargo propio sin ítems')
        self.funcionario.cargo = cargo
        self.funcionario.save(update_fields=['cargo'])
        respuesta = self.abrir()
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta.context['f_cargo'], str(cargo.pk))
        self.assertContains(respuesta, f'<option value="{cargo.pk}" selected>{cargo.nombre}</option>', html=True)
        self.assertEqual(respuesta.context['pagina'].paginator.count, 0)
        self.assertEqual(respuesta.context['seguimiento']['total'], 0)
        self.assertNotContains(respuesta, 'Contacto colega')
        respuesta = self.abrir(cargo='')
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta.context['pagina'].paginator.count, 2)
        self.assertEqual(respuesta.context['seguimiento']['total'], 2)
        self.assertNotContains(respuesta, 'Contacto ajeno')

    def test_listado_contactos_cargo_default_y_todos(self):
        r = self.abrir()
        self.assertEqual(r.status_code, 200)
        for texto in ('Contacto colega', 'Junta colega', '+56955555555', 'Contacto histórico colega', self.cargo.nombre):
            self.assertContains(r, texto)
        for texto in ('Contacto otro cargo', 'Contacto ajeno', 'Histórico otro cargo', 'Histórico ajeno',
                      'Dependencia privada', 'Nota privada colega', self.item_otra_delegacion.nombre):
            self.assertNotContains(r, texto)
        self.assertEqual(r.context['seguimiento']['total'], 1)
        self.assertEqual(r.context['pagina'].paginator.count, 1)
        for nombre, pk in [('solicitud_detalle', self.peer.pk), ('solicitud_foto', self.peer.pk),
                           ('archivo_evidencia', self.evidencia.pk), ('validar', self.evidencia.pk)]:
            self.assertNotContains(r, reverse('actividades:' + nombre, args=[pk]))
        r = self.abrir(cargo='')
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, 'Contacto otro cargo')
        self.assertContains(r, 'Histórico otro cargo')
        self.assertNotContains(r, 'Contacto ajeno')
        self.assertNotContains(r, 'Histórico ajeno')
        self.assertEqual(r.context['pagina'].paginator.count, 2)
        self.assertEqual(r.context['seguimiento']['total'], 2)
        self.assertEqual(r.context['seguimiento']['avisos']['por_vencer'], 2)
        self.assertEqual(self.abrir(cargo=self.otro_cargo.pk).context['seguimiento']['total'], 1)

    def test_rutas_privadas_siguen_denegadas_sin_mutar(self):
        before = self.abrir().context['seguimiento']['total']
        for nombre in ('solicitud_detalle', 'solicitud_foto'):
            self.assertEqual(self.client.get(reverse('actividades:' + nombre, args=[self.peer.pk])).status_code, 404)
        self.assertEqual(self.client.get(reverse('actividades:archivo_evidencia', args=[self.evidencia.pk])).status_code, 404)
        for nombre in ('solicitud_estado', 'solicitud_reasignar', 'solicitud_revisar'):
            self.assertIn(self.client.post(reverse('actividades:' + nombre, args=[self.peer.pk]),
                {'revision': 1, 'estado': 'en_proceso', 'accion': 'aprobar'}).status_code, (403, 404))
        self.peer.refresh_from_db()
        self.assertEqual((self.peer.estado, self.peer.revision), ('ingresado', 1))
        self.assertEqual(self.abrir().context['seguimiento']['total'], before)
        self.assertEqual((Solicitud.objects.count(), Actividad.objects.count()), (3, 3))

    def test_cargos_invalidos_y_aislamiento_global(self):
        foreign_cargo = Cargo.objects.create(nombre='Cargo ajeno sin opciones')
        self.item_otra_delegacion.cargo = foreign_cargo
        self.item_otra_delegacion.save(update_fields=['cargo'])
        before = self.abrir().context['seguimiento']['avisos']
        for cargo in ('abc', '-1', '99999999999999999999999', str(foreign_cargo.pk)):
            self.assertEqual(self.abrir(cargo=cargo).status_code, 400)
            self.assertEqual(self.abrir().context['seguimiento']['avisos'], before)
        self.assertEqual((Solicitud.objects.count(), Actividad.objects.count()), (3, 3))
        self.assertNotContains(self.abrir(), foreign_cargo.nombre)
        for usuario in (self.coordinador, self.administrador):
            self.client.force_login(usuario)
            r = self.abrir()
            self.assertEqual(r.status_code, 200)
            self.assertEqual(r.context['seguimiento']['total'], 3)
            for texto in ('Contacto colega', 'Contacto ajeno', 'Junta colega', '+56955555555',
                          self.par.get_full_name(), '/actividades/solicitudes/', '/archivo/'):
                self.assertNotContains(r, texto)

    def test_cargo_del_item_y_consultas_constantes(self):
        with CaptureQueriesContext(connection) as inicial:
            r = self.abrir()
            self.assertEqual(r.status_code, 200)
        for indice in range(6):
            self.solicitud(self.par, self.item, f'Contacto carga {indice}')
            self.crear_actividad(funcionario=self.par, ingresa_agenda=True)
        with CaptureQueriesContext(connection) as ampliado:
            r = self.abrir()
            self.assertEqual(r.status_code, 200)
        self.assertEqual(len(ampliado), len(inicial))
        # A later personnel transfer must not recategorize historical item work.
        self.par.cargo = self.otro_cargo
        self.par.save(update_fields=['cargo'])
        self.assertContains(self.abrir(), 'Contacto colega')
        self.assertNotContains(self.abrir(cargo=self.otro_cargo.pk), 'Contacto colega')
        self.assertEqual(self.abrir().context['seguimiento']['total'], 7)

    def test_historial_entrega_y_foto_post_de_par_denegados(self):
        for nombre, pk, codigo in [('historial_actividad', self.act.pk, 404),
                                  ('entregar', self.act.pk, 404),
                                  ('corregir', self.evidencia.pk, 404),
                                  ('validar', self.evidencia.pk, 403)]:
            r = self.client.get(reverse('actividades:' + nombre, args=[pk]))
            self.assertEqual(r.status_code, codigo)
            if nombre != 'historial_actividad':
                r = self.client.post(reverse('actividades:' + nombre, args=[pk]),
                                     {'accion': 'aprobar', 'foto': imagen_png('peer.png')})
                self.assertEqual(r.status_code, codigo)
        r = self.client.post(reverse('actividades:solicitud_foto', args=[self.peer.pk]),
                             {'revision': 1, 'foto': imagen_png('denegada.png')})
        self.assertEqual(r.status_code, 404)
        self.peer.refresh_from_db()
        self.assertEqual((self.peer.estado, self.peer.revision), ('ingresado', 1))
        self.assertEqual(self.abrir().context['seguimiento']['total'], 1)

    def test_ui_un_formulario_y_permisos_propios(self):
        propia = self.solicitud(self.funcionario, self.item, 'Contacto propio')
        r = self.abrir(cargo='')
        tags = Tags(r.content.decode()).tags
        self.assertEqual(sum(tag == 'h1' for tag, attrs in tags), 1)
        self.assertEqual(sum(tag == 'form' and attrs.get('method') == 'get' for tag, attrs in tags), 1)
        self.assertEqual(sum(attrs.get('role') == 'region' for tag, attrs in tags), 1)
        self.assertContains(r, 'name="cargo"')
        self.assertContains(r, 'Filtros históricos')
        self.assertContains(r, 'Fecha registrada')
        self.assertContains(r, reverse('actividades:solicitud_detalle', args=[propia.pk]))
        self.assertContains(r, reverse('actividades:registrar'))
        self.assertNotContains(r, reverse('actividades:solicitud_nueva'))
        self.client.force_login(self.delegado)
        r = self.abrir()
        self.assertEqual(r.context['seguimiento']['total'], 3)
        self.assertContains(r, reverse('actividades:solicitud_detalle', args=[self.peer.pk]))
        self.assertContains(r, reverse('actividades:solicitud_nueva'))
