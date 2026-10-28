"""Selector de tema Claro/Oscuro: el oscuro define sus propias variables y el navbar muestra el selector."""
from pathlib import Path
import re

from django.conf import settings
from django.contrib.auth.models import AnonymousUser
from django.contrib.staticfiles import finders
from django.contrib.staticfiles.views import serve
from django.templatetags.static import static
from django.template.loader import render_to_string
from django.test import RequestFactory, SimpleTestCase, TestCase, override_settings
from django.urls import reverse

from cuentas.models import Usuario
from cuentas.validadores import Rol

CSS = Path(settings.BASE_DIR) / 'agenda' / 'static' / 'agenda' / 'tema.css'
VARIABLES = ('--bg', '--surface', '--ink', '--muted', '--line', '--accent', '--accent-fg',
             '--nav', '--nav-2', '--soft', '--ok', '--warn', '--bad')


class TemaCssTests(SimpleTestCase):
    def test_oscuro_define_todas_las_variables_sin_depender_del_sistema(self):
        css = CSS.read_text(encoding='utf-8')
        inicio = css.index(':root[data-theme="oscuro"]{')
        bloque = css[inicio:css.index('}', inicio)]
        for variable in VARIABLES:
            with self.subTest(variable=variable):
                self.assertIn(f'{variable}:', bloque)
        self.assertIn('color-scheme:dark', bloque)

    def test_claro_y_oscuro_definen_las_mismas_variables(self):
        css = CSS.read_text(encoding='utf-8')
        for tema in ('claro', 'oscuro'):
            inicio = css.index(f':root[data-theme="{tema}"]{{')
            bloque = css[inicio:css.index('}', inicio)]
            for variable in VARIABLES:
                with self.subTest(tema=tema, variable=variable):
                    self.assertIn(f'{variable}:', bloque)

    def test_preferencia_del_sistema_solo_aplica_sin_tema_elegido(self):
        ruta = finders.find('agenda/base.css')
        self.assertIsNotNone(ruta, 'El CSS global debe ser un recurso estático localizable.')
        base = Path(ruta).read_text(encoding='utf-8')
        self.assertIn(':root:not([data-theme]){', base)
        self.assertNotIn('data-theme="light"', base)

    def test_base_carga_estilos_globales_antes_del_tema_y_del_modulo(self):
        request = RequestFactory().get('/')
        request.user = AnonymousUser()
        html = render_to_string('agenda/base_agenda.html', request=request)
        enlaces = [f'href="{static(nombre)}' for nombre in (
            'agenda/base.css', 'agenda/tema.css', 'agenda/agenda.css')]
        for enlace in enlaces:
            self.assertIn(enlace, html)
        self.assertLess(html.index(enlaces[0]), html.index(enlaces[1]))
        self.assertLess(html.index(enlaces[1]), html.index(enlaces[2]))
        self.assertNotIn('<style>', html)

    @override_settings(DEBUG=True)
    def test_componentes_compartidos_tienen_una_definicion_canonica(self):
        respuesta = serve(RequestFactory().get('/static/agenda/agenda.css'), 'agenda/agenda.css')
        try:
            self.assertEqual(respuesta.status_code, 200)
            self.assertEqual(respuesta['Content-Type'].split(';')[0], 'text/css')
            css = b''.join(respuesta.streaming_content).decode('utf-8')
            css = re.sub(r'/\*.*?\*/', '', css, flags=re.S)
            selectores = re.findall(r'([^{}]+)\{', css)
            selectores = [selector.strip() for selector in selectores]
            componentes = (
                '.pg-head', '.pg-head h1', '.pg-sub', '.pg-actions', '.volver',
                '.volver:hover', '.stack', '.center', '.split', '.sep', '.mini',
                '.num-ok', '.num-bad', '.num-warn', '.pills', '.pill', '.pill:hover',
                '.pill.on', '.avatar', '.avatar.lg', '.avatar.sm', '.meter',
                '.meter svg', '.meter .num', '.meter .num b', '.meter .num span',
                '.meter circle.arco', '.cum', '.cum .track', '.cum .fill', '.fill.v',
                '.fill.a', '.fill.r', '.cum .txt', '.cum .txt b', 'td.r,th.r',
                '.cargo-pond', '.persona', '.persona .id', '.persona .id b',
                '.persona .id span', '.persona .linea', '.zona', '.zona:hover',
                '.zona.off', '.resumen', '.resumen h2', '.resumen .big', '.resumen .lab',
            )
            for selector in componentes:
                with self.subTest(selector=selector):
                    self.assertEqual(selectores.count(selector), 1)
            self.assertEqual(selectores.count('.grid.g-4-1'), 2)
            self.assertEqual(len(re.findall(r'@media\s*\(max-width:900px\)', css)), 1)
            self.assertIn('.periodo-filtro{align-items:flex-end}', css)
            self.assertIn('.perfil-actividades .btn:hover{box-shadow:0 0 0 1px var(--accent)}', css)
        finally:
            respuesta.close()

    @override_settings(DEBUG=True)
    def test_css_global_se_sirve_como_archivo_estatico(self):
        request = RequestFactory().get('/static/agenda/base.css')
        respuesta = serve(request, 'agenda/base.css')
        try:
            self.assertEqual(respuesta.status_code, 200)
            self.assertEqual(respuesta['Content-Type'].split(';')[0], 'text/css')
            contenido = b''.join(respuesta.streaming_content).decode('utf-8')
            self.assertIn('--bg:#F6F2EA', contenido)
            self.assertIn('.btn.ok{', contenido)
            self.assertIn('.btn.bad{', contenido)
        finally:
            respuesta.close()


@override_settings(PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])
class TemaNavbarTests(TestCase):
    def test_selector_visible_en_la_pagina_publica_y_en_cada_rol(self):
        self.assertContains(self.client.get(reverse('cuentas:login')), 'data-tema="oscuro"')
        for rol in (Rol.ADMINISTRADOR, Rol.COORDINADOR):
            usuario = Usuario.objects.create_user(
                f'{rol.lower()}@example.com', 'Prueba!Segura-73', first_name='Ana', last_name='Pérez', rol=rol)
            with self.subTest(rol=rol):
                self.client.force_login(usuario)
                respuesta = self.client.get(reverse('cuentas:inicio'), follow=True)
                self.assertContains(respuesta, 'data-tema="claro"')
                self.assertContains(respuesta, 'data-tema="oscuro"')
