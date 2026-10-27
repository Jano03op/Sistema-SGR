"""Selector de tema Claro/Oscuro: el oscuro define sus propias variables y el navbar muestra el selector."""
from pathlib import Path

from django.conf import settings
from django.test import SimpleTestCase, TestCase, override_settings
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
        base = (Path(settings.BASE_DIR) / 'templates' / 'base.html').read_text(encoding='utf-8')
        self.assertIn(':root:not([data-theme]){', base)
        self.assertNotIn('data-theme="light"', base)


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
