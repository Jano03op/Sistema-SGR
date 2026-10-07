from django.test import SimpleTestCase
from django.urls import reverse


class EsqueletoPublicoTests(SimpleTestCase):
    """Contrato HTTP de la maqueta; no verifica CRUD ni utiliza la base de datos."""

    def test_nombre_login_resuelve_ruta_publica(self):
        self.assertEqual(reverse("cuentas:login"), "/login/")

    def test_portada_publica_renderiza_enlace_login(self):
        respuesta = self.client.get("/")
        self.assertEqual(respuesta.status_code, 200)
        self.assertTemplateUsed(respuesta, "landing.html")
        self.assertContains(respuesta, 'href="/login/"')
        self.assertContains(respuesta, "Ingresar al sistema")

    def test_login_renderiza_pagina_y_navegacion_publica(self):
        respuesta = self.client.get("/login/")
        self.assertEqual(respuesta.status_code, 200)
        self.assertTemplateUsed(respuesta, "cuentas/login.html")
        self.assertTemplateUsed(respuesta, "includes/nav_publico.html")
        self.assertContains(respuesta, 'href="/login/"')

    def test_login_advierte_autenticacion_no_implementada(self):
        respuesta = self.client.get("/login/")
        self.assertContains(respuesta, "Autenticación no implementada")
        self.assertContains(respuesta, 'disabled aria-describedby="aviso-autenticacion"')
        self.assertContains(respuesta, 'type="submit" disabled')

    def test_login_rechaza_credenciales_sin_crear_sesion(self):
        respuesta = self.client.post(
            "/login/",
            {"username": "usuario_ficticio", "password": "dato_ficticio"},
        )
        self.assertEqual(respuesta.status_code, 405)
        self.assertNotIn("Location", respuesta.headers)
        self.assertNotIn("sessionid", respuesta.cookies)
