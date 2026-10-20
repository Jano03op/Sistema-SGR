"""Complementos de la agenda: Tubo paginado, selector de tema y usuarios de demostración."""

from django.contrib.auth import authenticate
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse

from actividades.historial import CambioActividad
from actividades.models import Actividad, Evidencia
from actividades.tests.base import BaseActividades
from cuentas.models import Usuario
from cuentas.validadores import Rol


class TuboPaginadoTests(BaseActividades):
    def setUp(self):
        for i in range(25):
            self.crear_actividad(descripcion=f"Marcada {i:02d}", ingresa_agenda=True)

    def abrir(self, **parametros):
        self.client.force_login(self.funcionario)
        return self.client.get("/agenda/tubo/", parametros)

    def test_20_por_pagina_y_conserva_filtros(self):
        primera = self.abrir(estado="sin_evidencia")
        self.assertEqual(len(primera.context["actividades"]), 20)
        self.assertContains(primera, "Mostrando 1–20 de 25 actividades en la agenda")
        self.assertContains(primera, "estado=sin_evidencia&amp;pagina=2")
        self.assertEqual(len(self.abrir(estado="sin_evidencia", pagina=2).context["actividades"]), 5)

    def test_el_resumen_global_no_se_pagina(self):
        self.client.force_login(self.coordinador)
        respuesta = self.client.get("/agenda/tubo/")
        self.assertEqual(respuesta.status_code, 200)
        self.assertNotIn("pagina", respuesta.context)


class TemaTests(TestCase):
    def test_landing_y_login_ofrecen_el_selector(self):
        for ruta in ("/", reverse("cuentas:login")):
            respuesta = self.client.get(ruta)
            self.assertContains(respuesta, 'data-tema="claro"')
            self.assertContains(respuesta, 'data-tema="oscuro"')
            self.assertContains(respuesta, "agenda/tema.css")


@override_settings(PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"])
class UsuariosDeDemostracionTests(TestCase):
    def test_crea_un_usuario_por_rol_con_actividades_e_historial(self):
        import tempfile

        with override_settings(MEDIA_ROOT=tempfile.mkdtemp()):
            call_command("crear_usuarios_demo", por_cargo=1, verbosity=0)
        self.assertEqual(Usuario.objects.filter(rol=Rol.ADMINISTRADOR).count(), 1)
        self.assertEqual(Usuario.objects.filter(rol=Rol.COORDINADOR).count(), 1)
        self.assertEqual(Usuario.objects.filter(rol=Rol.DELEGADO).count(), 6)
        self.assertEqual(Usuario.objects.filter(rol=Rol.FUNCIONARIO).count(), 54)
        for correo in ("administrador@sgr.demo", "coordinador@sgr.demo", "delegado.centro@sgr.demo",
                       "funcionario.centro@sgr.demo"):
            self.assertIsNotNone(authenticate(username=correo, password="SgrDemo-2026"), correo)
        self.assertTrue(Actividad.objects.exists())
        self.assertTrue(Actividad.objects.filter(codigo__regex=r"^ACT-\d{4}-\d{6}$").count() == Actividad.objects.count())
        self.assertTrue(CambioActividad.objects.exists())
        self.assertTrue(Evidencia.objects.filter(estado="aprobada").exists())
