"""Navegación pública de los roles que operan Actividades."""

from html.parser import HTMLParser

from django.test import Client
from django.urls import reverse

from .base import BaseActividades


class Menu(HTMLParser):
    def __init__(self, contenido):
        super().__init__()
        self.enlaces = {}
        self.formularios = []
        self.campos = {}
        self.href = None
        self.feed(contenido)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "a":
            self.href = attrs.get("href")
        elif tag == "form":
            self.formularios.append(attrs)
        elif tag == "input" and attrs.get("name"):
            self.campos[attrs["name"]] = attrs.get("value", "")

    def handle_endtag(self, tag):
        if tag == "a":
            self.href = None

    def handle_data(self, data):
        if self.href is not None and data.strip():
            self.enlaces[data.strip()] = self.href


class NavegacionActividadesTests(BaseActividades):
    def abrir_inicio(self, usuario):
        self.client.force_login(usuario)
        respuesta = self.client.get("/cuentas/inicio/", follow=True)
        self.assertEqual(respuesta.status_code, 200)
        return Menu(respuesta.content.decode())

    def comprobar_destinos(self, usuario, destinos, pendientes):
        menu = self.abrir_inicio(usuario)
        for texto, destino in destinos.items():
            with self.subTest(enlace=texto):
                # Un destino puede ser el nombre de una ruta o (nombre, "#ancla").
                nombre, ancla = (destino, "") if isinstance(destino, str) else destino
                self.assertEqual(menu.enlaces[texto], reverse(nombre) + ancla)
                self.assertEqual(self.client.get(menu.enlaces[texto]).status_code, 200)
        for texto in pendientes:
            self.assertEqual(menu.enlaces[texto], "#")

    def test_funcionario_accede_a_registro_actividades_y_tubo(self):
        self.comprobar_destinos(self.funcionario, {
            "Mi perfil": "agenda:pantallas:perfil",
            "Registrar actividad": "agenda:pantallas:actividad_nueva",
            "Mis actividades": "agenda:pantallas:actividades",
            "El Tubo": "agenda:pantallas:tubo",
            "Historial de cambios": "actividades:cambios",
        }, [])
        self.assertNotIn("Buscar por código", self.abrir_inicio(self.funcionario).enlaces)

    def test_delegado_accede_a_tablero_asignacion_y_validacion(self):
        self.comprobar_destinos(self.delegado, {
            "Tablero": "agenda:pantallas:dashboard",
            "Ponderaciones": "agenda:pantallas:ponderaciones",
            "Funcionarios": "cuentas:gestion_usuarios_list",
            "Asignar actividad": "agenda:pantallas:actividad_nueva",
            "Mis actividades": "agenda:pantallas:actividades",
            "Validación": "agenda:pantallas:validacion",
            "Historial": ("agenda:pantallas:validacion", "#historial"),
            "Historial de cambios": "actividades:cambios",
            "El Tubo": "agenda:pantallas:tubo",
        }, [])
        menu = self.abrir_inicio(self.delegado)
        for retirado in ("Buscar por código", "Ítems", "Pautas y metas"):
            self.assertNotIn(retirado, menu.enlaces)

    def comprobar_cuenta_y_salida(self, usuario):
        self.client = Client(enforce_csrf_checks=True)
        menu = self.abrir_inicio(usuario)
        self.assertEqual(menu.enlaces["Mi cuenta"], reverse("cuentas:mi_cuenta"))
        self.assertEqual(self.client.get(menu.enlaces["Mi cuenta"]).status_code, 200)
        formulario = next(f for f in menu.formularios
                          if f.get("action") == reverse("cuentas:salir"))
        self.assertEqual(formulario["method"].lower(), "post")
        self.assertTrue(menu.campos["csrfmiddlewaretoken"])
        self.assertEqual(self.client.get(formulario["action"]).status_code, 405)
        self.assertEqual(self.client.post(formulario["action"]).status_code, 403)
        self.assertEqual(self.client.get("/cuentas/inicio/", follow=True).status_code, 200)
        respuesta = self.client.post(formulario["action"], {
            "csrfmiddlewaretoken": menu.campos["csrfmiddlewaretoken"],
        })
        self.assertEqual(respuesta.status_code, 302)
        self.assertEqual(self.client.get("/cuentas/inicio/").status_code, 302)

    def test_funcionario_conserva_cuenta_y_salida_post(self):
        self.comprobar_cuenta_y_salida(self.funcionario)

    def test_delegado_conserva_cuenta_y_salida_post(self):
        self.comprobar_cuenta_y_salida(self.delegado)
