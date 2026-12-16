"""Iniciales consistentes y navegación principal del Funcionario."""
from django.template import Context, Template
from django.test import override_settings
from django.urls import reverse

from actividades.tests.base import BaseActividades, crear_usuario
from cuentas.validadores import Rol
from indicadores.tablero_metas import iniciales


class InicialesTests(BaseActividades):
    def setUp(self):
        self.persona = crear_usuario('andres@example.com', Rol.FUNCIONARIO,
                                     self.delegacion, self.cargo)
        self.persona.first_name = 'Andrés'
        self.persona.last_name = 'Godoy Aguirre'
        self.persona.save(update_fields=['first_name', 'last_name'])

    def test_una_sola_funcion_para_avatar_y_tablero(self):
        self.assertEqual(self.persona.iniciales, 'AG')
        self.assertEqual(iniciales(self.persona), 'AG')
        plantilla = Template('{% load agenda_extras %}{{ persona|iniciales }}')
        self.assertEqual(plantilla.render(Context({'persona': self.persona})), 'AG')

    @override_settings(PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])
    def test_barra_superior_perfil_y_cuenta_coinciden(self):
        self.client.force_login(self.persona)
        for ruta in (reverse('cuentas:inicio'), reverse('agenda:perfil')):
            with self.subTest(ruta=ruta):
                self.assertContains(self.client.get(ruta), '<span class="av">AG</span>', html=True)
        self.assertContains(self.client.get(reverse('cuentas:mi_cuenta')),
                            '<span class="mcu-av" aria-hidden="true">AG</span>', html=True)


class NavegacionPrincipalFuncionarioTests(BaseActividades):
    def setUp(self):
        self.client.force_login(self.funcionario)

    def test_principal_tiene_inicio_y_mi_cumplimiento_con_un_solo_activo(self):
        for ruta, nombre in ((reverse('cuentas:inicio'), 'Inicio'),
                             (reverse('agenda:perfil'), 'Mi cumplimiento')):
            with self.subTest(ruta=ruta):
                html = self.client.get(ruta).content.decode()
                principal = html.split('<span class="sidebar-heading">PRINCIPAL</span>', 1)[1]
                principal = principal.split('</div>', 1)[0]
                self.assertIn('href="/cuentas/inicio/"', principal)
                self.assertIn('href="/agenda/perfil/"', principal)
                self.assertEqual(principal.count('aria-current="page"'), 1)
                self.assertRegex(principal, rf'<a href="{ruta}"[^>]*aria-current="page"[^>]*>',)
                self.assertIn(f'title="{nombre}"', principal)
