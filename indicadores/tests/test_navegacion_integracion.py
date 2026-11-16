"""Los dos destinos de metas se alcanzan entre sí desde páginas reales (S2).

``BaseAsignaciones`` aporta delegación, cargo, funcionarios y plantilla del período abierto.
Las pruebas navegan con el cliente HTTP autenticado del Delegado: la pantalla de
asignaciones tiene que mostrar la navegación completa, marcar su propio destino como página
actual y ofrecer el regreso a Ítems y Metas, sin saltar a otra persona ni a otro período.
"""
import re

from django.test import override_settings
from django.urls import reverse

from indicadores.tests.asignaciones_fixtures import BaseAsignaciones
from organizacion.tests.test_navegacion import EnlacesNavbar


def _nav(html):
    return EnlacesNavbar(html).enlaces


def _marcado(html, url):
    """¿El enlace a ``url`` está marcado con ``aria-current="page"``?"""
    return re.search(r'<a[^>]*href="%s"[^>]*aria-current="page"' % re.escape(url), html)


@override_settings(PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])
class NavegacionAsignacionesTests(BaseAsignaciones):
    def abrir(self, nombre, datos=None):
        self.client.force_login(self.delegado)
        respuesta = self.client.get(reverse(nombre), datos or {})
        self.assertEqual(respuesta.status_code, 200)
        return respuesta.content.decode()

    def test_pagina_de_asignaciones_ofrece_la_plantilla_y_los_reconocimientos(self):
        html = self.abrir('indicadores:asignaciones')
        self.assertIn((reverse('indicadores:metas'), 'Ítems y Metas'), _nav(html))
        self.assertIn((reverse('organizacion:felicitacion_reclamo_list'),
                       'Felicitaciones y reclamos'), _nav(html))

    def test_pagina_de_asignaciones_marca_su_propio_destino(self):
        html = self.abrir('indicadores:asignaciones')
        self.assertIn((reverse('indicadores:asignaciones'), 'Asignaciones individuales'),
                      _nav(html))
        self.assertTrue(_marcado(html, reverse('indicadores:asignaciones')))
        # Ítems y Metas queda como destino hermano, no como página actual.
        self.assertFalse(_marcado(html, reverse('indicadores:metas')))

    def test_pagina_de_metas_ofrece_las_asignaciones_y_se_marca_a_si_misma(self):
        html = self.abrir('indicadores:metas')
        self.assertIn((reverse('indicadores:asignaciones'), 'Asignaciones individuales'),
                      _nav(html))
        self.assertTrue(_marcado(html, reverse('indicadores:metas')))
        self.assertFalse(_marcado(html, reverse('indicadores:asignaciones')))

    def test_la_navegacion_no_arrastra_la_persona_elegida(self):
        """Los destinos del nav son estables: elegir una persona no reescribe sus enlaces."""
        self.guardar(self.funcionario, {self.item.pk: (60, 10), self.segundo_item.pk: (40, 5)})
        html = self.abrir('indicadores:asignaciones', {'funcionario': self.funcionario.pk})
        destinos = dict(_nav(html))
        self.assertEqual(destinos[reverse('indicadores:asignaciones')],
                         'Asignaciones individuales')
        self.assertNotIn('funcionario=', destinos[reverse('indicadores:asignaciones')])
        self.assertNotIn('periodo=', destinos[reverse('indicadores:metas')])
