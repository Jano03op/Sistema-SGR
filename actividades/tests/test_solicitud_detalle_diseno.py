"""Presentación del detalle mediante HTTP y base efímera."""
import re
from datetime import timedelta
from html.parser import HTMLParser
from django.test import override_settings
from django.urls import reverse
from organizacion.models import ReglaAlerta

from .base import HOY
from actividades.solicitudes import Solicitud
from .test_solicitudes import SolicitudesTests


class Formularios(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.forms = []
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        if tag == 'form':
            self.forms.append(dict(attrs))


@override_settings(PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])
class DetalleDisenoTests(SolicitudesTests):
    def test_agrupacion_anclas_y_mensaje_unico(self):
        url = self.nueva()
        r = self.client.get(url)
        self.assertContains(r, 'Solicitud ingresada en el Tubo. Todavía no suma a las metas.', count=1)
        for texto in ('<h1>', 'Contacto y territorio', 'Compromiso municipal',
                      'id="actualizar-avance"', 'id="historial-seguimiento"',
                      'solicitud-detalle.css'):
            self.assertContains(r, texto)

    def test_contrato_formularios_por_rol(self):
        url = self.nueva()
        for usuario, acciones in ((self.funcionario, ('estado/', 'foto/')),
                                  (self.delegado, ('estado/', 'reasignar/', 'reprogramar/'))):
            self.client.force_login(usuario)
            r = self.client.get(url)
            forms = [f for f in Formularios(r.content.decode()).forms
                     if f.get('action', '').startswith(url)]
            self.assertEqual({f['action'] for f in forms}, {url + a for a in acciones})
            self.assertTrue(all(f['method'] == 'post' for f in forms))
            self.assertContains(r, 'name="csrfmiddlewaretoken"')
            self.assertContains(r, 'name="revision" value="1"',
                                count=3 if usuario == self.delegado else 2)
            if usuario == self.funcionario:
                self.assertEqual(forms[1]['enctype'], 'multipart/form-data')

    def test_revision_errores_y_ancla_preservados(self):
        from .base import imagen_png
        url = self.nueva()
        self.assertEqual(self.client.post(url + 'foto/', {
            'revision': self.revision(url), 'foto': imagen_png()}).status_code, 302)
        self.client.force_login(self.delegado)
        r = self.client.get(url)
        self.assertContains(r, 'id="revision-evidencia"')
        self.assertContains(r, 'id="historial-seguimiento"')
        self.assertNotContains(r, 'id="actualizar-avance"')
        revision = self.revision(url)
        r = self.client.post(url + 'revisar/', {'revision': revision, 'accion': 'rechazar'})
        self.assertContains(r, 'El motivo del rechazo es obligatorio.', status_code=400)
        self.assertContains(r, '<option value="rechazar" selected>Rechazar</option>', status_code=400, html=True)
        self.assertEqual(self.revision(url), revision)
        r = self.client.post(url + 'revisar/', {
            'revision': 999, 'accion': 'rechazar', 'motivo': 'No guardar decisión'})
        self.assertContains(r, 'La solicitud cambió. Recargue antes de reintentar.', status_code=409)
        self.assertNotContains(self.client.get(url), 'No guardar decisión')
        self.assertEqual(self.revision(url), revision
)

    def _pk(self, url):
        return int(url.rstrip('/').rsplit('/', 1)[-1])

    def test_tarjeta_unica_de_acciones_para_delegado(self):
        """S6: una sola tarjeta de acciones con pestañas condicionales nativas."""
        url = self.nueva()
        self.client.force_login(self.delegado)
        r = self.client.get(url)
        self.assertContains(r, 'data-pestanas', count=1)
        for ancla in ('#actualizar-avance', '#reasignar-compromiso', '#reprogramar-compromiso'):
            self.assertContains(r, f'href="{ancla}"')
            self.assertContains(r, f'id="{ancla[1:]}"')
        for boton in ('Guardar avance', 'Reasignar', 'Guardar nuevo plazo'):
            self.assertContains(r, boton)
        # Los roles de pestaña los agrega JavaScript: el marcado servido queda nativo
        # y todas las pestañas son visibles sin JavaScript (ningún panel oculto).
        self.assertNotContains(r, 'role="tablist"')
        self.assertNotContains(r, 'role="tab"')
        html = r.content.decode()
        self.assertIsNone(re.search(
            r'<div id="(actualizar-avance|reasignar-compromiso|reprogramar-compromiso)"[^>]*hidden', html))
        # S7: la barra de anclas subrayadas desaparece; las anclas de sección quedan.
        self.assertNotContains(r, 'detalle-indice')
        self.assertContains(r, 'id="historial-seguimiento"')
        # «Resultado y metas» sigue arriba, como bloque independiente de la tarjeta.
        self.assertLess(html.index('Resultado y metas'), html.index('data-pestanas'))

    def test_tarjeta_para_funcionario_y_revision_del_delegado(self):
        """Las pestañas se limitan a las acciones del rol y estado actual."""
        url = self.nueva()
        self.client.force_login(self.funcionario)
        r = self.client.get(url)
        self.assertContains(r, 'href="#actualizar-avance"')
        self.assertNotContains(r, 'href="#reasignar-compromiso"')
        self.assertNotContains(r, 'href="#reprogramar-compromiso"')
        self.assertNotContains(r, 'id="revision-evidencia"')
        Solicitud.objects.filter(pk=self._pk(url)).update(estado='por_verificar')
        self.client.force_login(self.delegado)
        r = self.client.get(url)
        self.assertNotContains(r, 'data-pestanas')
        self.assertNotContains(r, 'id="actualizar-avance"')
        self.assertContains(r, 'id="revision-evidencia"')
        self.assertContains(r, 'Guardar decisión')

    def test_opciones_del_nuevo_responsable(self):
        """S7: nombre y cargo del nuevo responsable, sin consultas por opción."""
        from django.db import connection
        from django.test.utils import CaptureQueriesContext

        from .base import crear_usuario
        from cuentas.validadores import Rol

        url = self.nueva()
        self.client.force_login(self.delegado)
        with CaptureQueriesContext(connection) as una:
            self.client.get(url)
        crear_usuario('otro.responsable@example.com', Rol.FUNCIONARIO,
                      self.delegacion, self.cargo)
        with CaptureQueriesContext(connection) as dos:
            r = self.client.get(url)
        self.assertEqual(len(una), len(dos),
                         'rotular cada opción no debe consultar el cargo por fila')
        self.assertContains(r, 'Prueba Funcionario (Cargo demo)')

    def test_alerta_de_plazo_concisa(self):
        """S7: aviso conciso con prioridad real; sin regla activa, sin prioridad."""
        solicitud = Solicitud.objects.create(
            funcionario=self.funcionario, creador=self.funcionario, item=self.item,
            descripcion="Plazo vencido", contacto="Ana Vecina",
            fecha_limite=HOY - timedelta(days=7))
        url = reverse("actividades:solicitud_detalle", args=[solicitud.pk])
        r = self.client.get(url)
        detalle = r.content.decode().split('<article class="solicitud-detalle">', 1)[1]
        self.assertIn('Vencida hace 7 días · Crítica', detalle)
        # Sin días fijados en la plantilla y sin el nombre ni el valor de la regla.
        for texto in ('La fecha límite ya pasó', 'faltan más de', 'Solicitud vencida', 'critica'):
            self.assertNotIn(texto, detalle)
        ReglaAlerta.objects.update(activa=False)
        r = self.client.get(url)
        detalle = r.content.decode().split('<article class="solicitud-detalle">', 1)[1]
        self.assertIn('Aviso desactivado', detalle)
        for texto in ('Vencida hace 7 días', 'Crítica', 'Advertencia'):
            self.assertNotIn(texto, detalle)
