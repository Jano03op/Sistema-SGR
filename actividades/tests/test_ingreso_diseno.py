"""Estructura pública del registro guiado, sin depender del almacenamiento interno."""
from datetime import timedelta
from html.parser import HTMLParser
from unittest.mock import patch

from .base import HOY
from .test_vistas import BaseVistas, url


class Marcado(HTMLParser):
    def __init__(self, contenido):
        super().__init__()
        self.nodos = []
        self.feed(contenido)

    def handle_starttag(self, tag, attrs):
        self.nodos.append((tag, dict(attrs)))

    def por_id(self, identificador):
        return next(attrs for _, attrs in self.nodos if attrs.get('id') == identificador)


class IngresoDiseno(BaseVistas):
    def setUp(self):
        self.entrar(self.funcionario)
        self.enterContext(patch('django.utils.timezone.localdate', return_value=HOY))

    def test_fecha_servidor_formulario_y_guia_accesible(self):
        otro_hoy = HOY + timedelta(days=1)
        with patch('django.utils.timezone.localdate', return_value=otro_hoy):
            respuesta = self.client.get(url('registrar'))
        html = Marcado(respuesta.content.decode())
        self.assertEqual(html.por_id('ingreso-form')['data-hoy'], otro_hoy.isoformat())
        self.assertEqual(html.por_id('ingreso-form')['enctype'], 'multipart/form-data')
        self.assertEqual(html.por_id('ingreso-destino')['aria-live'], 'polite')
        self.assertEqual(html.por_id('id_fecha')['value'], otro_hoy.isoformat())
        self.assertIn('min', html.por_id('id_fecha'))
        self.assertNotIn('required', html.por_id('id_foto'))
        self.assertContains(respuesta, 'name="csrfmiddlewaretoken"')
        for texto in ('Obligatorio', 'Opcional', 'JPG, PNG o WEBP, hasta 5 MB',
                      'revisión del delegado', 'Guardar actividad', 'Guardar e ingresar al Tubo'):
            self.assertContains(respuesta, texto)
        acciones = [a['value'] for t, a in html.nodos if t == 'button' and a.get('name') == 'accion_guardado']
        self.assertEqual(acciones, ['guardar', 'tubo'])
        for campo in ('junta_vecinos', 'dependencia', 'territorio', 'origen', 'area_persona'):
            self.assertNotIn('disabled', html.por_id('id_' + campo))

    def test_error_futuro_conserva_datos_y_enlaza_contacto(self):
        respuesta = self.client.post(url('registrar'), self.datos(
            fecha=(HOY + timedelta(days=1)).isoformat(), foto='', contacto='',
            descripcion='Visita comunitaria pendiente', territorio='Sector ficticio',
            accion_guardado='tubo'))
        self.assertEqual(respuesta.status_code, 200)
        html = Marcado(respuesta.content.decode())
        self.assertEqual(html.por_id('ingreso-form')['data-hoy'], HOY.isoformat())
        self.assertEqual(html.por_id('id_contacto')['aria-invalid'], 'true')
        self.assertContains(respuesta, 'href="#id_contacto"')
        self.assertContains(respuesta, 'Visita comunitaria pendiente')
        self.assertEqual(html.por_id('id_territorio')['value'], 'Sector ficticio')
        self.assertContains(respuesta, 'Obligatorio para una solicitud futura')
        self.assertContains(respuesta, 'id="ingreso-errores"')
        # Las listas públicas siguen vacías tras el rechazo.
        self.assertNotContains(self.client.get(url('mis_actividades')), 'Visita comunitaria pendiente')
        from django.urls import reverse
        self.assertNotContains(self.client.get(reverse('agenda:tubo')), 'Visita comunitaria pendiente')
