"""Usuarios de demostración: contraseña predefinida y común, y correos reales opcionales (recuperación de contraseña)."""
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory

from django.contrib.auth import authenticate
from django.core.management import CommandError, call_command
from django.test import TestCase, override_settings

from cuentas.models import Usuario
from cuentas.validadores import Rol

CLAVE = "Sgr_Demo2026v2"
DEMO = ("administrador@sgr.demo", "coordinador@sgr.demo", "delegado.centro@sgr.demo", "funcionario.centro@sgr.demo")
REALES = {"correo_coordinador": "coordinacion.real@example.com", "correo_delegado": "delegacion.real@example.com",
          "correo_funcionario": "funcionario.real@example.com"}


@override_settings(DEBUG=True, PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"])
class ClaveDeDemostracionTests(TestCase):
    def setUp(self):
        self.temporal = TemporaryDirectory()
        self.addCleanup(self.temporal.cleanup)
        ajustes = override_settings(MEDIA_ROOT=Path(self.temporal.name))
        ajustes.enable()
        self.addCleanup(ajustes.disable)

    def ejecutar(self, **opciones):
        salida = StringIO()
        call_command("crear_usuarios_demo", por_cargo=1, stdout=salida, stderr=StringIO(), no_color=True, **opciones)
        return salida.getvalue()

    def test_todas_las_cuentas_usan_la_clave_predefinida(self):
        salida = self.ejecutar()
        self.assertIn(f"CONTRASEÑA DE TODAS LAS CUENTAS: {CLAVE}", salida)
        for correo in DEMO:  # administrador, coordinador, delegado y funcionario
            self.assertIsNotNone(authenticate(username=correo, password=CLAVE), correo)
        # todas las demás también: ninguna recibe una clave distinta
        self.assertEqual(sum(1 for u in Usuario.objects.all() if u.check_password(CLAVE)), Usuario.objects.count())

    def test_la_clave_es_la_misma_en_cada_reinicio(self):
        self.ejecutar()
        self.ejecutar(limpiar=True)
        self.assertIsNotNone(authenticate(username=DEMO[0], password=CLAVE))

    def test_se_puede_indicar_otra_clave_y_se_valida(self):
        self.ejecutar(clave="Otra_Clave_2026x")
        self.assertIsNone(authenticate(username=DEMO[0], password=CLAVE))
        self.assertIsNotNone(authenticate(username=DEMO[0], password="Otra_Clave_2026x"))
        for debil in ("123", "12345678", "password"):
            with self.subTest(clave=debil):
                with self.assertRaises(CommandError):
                    self.ejecutar(clave=debil, limpiar=True)

    def test_correos_reales_reemplazan_solo_a_coordinador_delegado_y_funcionario(self):
        salida = self.ejecutar(**REALES)
        for rol, correo, antes in ((Rol.COORDINADOR, REALES["correo_coordinador"], "coordinador@sgr.demo"),
                                   (Rol.DELEGADO, REALES["correo_delegado"], "delegado.centro@sgr.demo"),
                                   (Rol.FUNCIONARIO, REALES["correo_funcionario"], "funcionario.centro@sgr.demo")):
            usuario = Usuario.objects.get(email=correo)
            self.assertEqual(usuario.rol, rol)
            self.assertIsNotNone(authenticate(username=correo, password=CLAVE), correo)  # misma clave predefinida
            self.assertFalse(Usuario.objects.filter(email=antes).exists())
            self.assertIn(correo, salida)  # aparece en la tabla de cuentas
        self.assertEqual(Usuario.objects.get(email=REALES["correo_delegado"]).delegacion.nombre, "Centro")
        self.assertEqual(Usuario.objects.get(email=REALES["correo_funcionario"]).cargo.nombre, "Rural")
        self.assertTrue(Usuario.objects.filter(email="administrador@sgr.demo").exists())  # el Administrador sigue siendo demo
        self.assertEqual(Usuario.objects.count(), 62)

    def test_limpiar_funciona_si_se_repiten_los_mismos_correos(self):
        self.ejecutar(**REALES)
        self.ejecutar(limpiar=True, **REALES)
        self.assertEqual(Usuario.objects.count(), 62)
        self.assertTrue(Usuario.objects.filter(email=REALES["correo_delegado"]).exists())

    def test_limpiar_sin_indicar_los_correos_reales_se_niega(self):
        self.ejecutar(**REALES)  # esas cuentas ya no son del dominio demo: sin indicarlas son «datos ajenos»
        with self.assertRaisesMessage(CommandError, "La base contiene datos ajenos a la demostración."):
            self.ejecutar(limpiar=True)
        self.assertTrue(Usuario.objects.filter(email=REALES["correo_coordinador"]).exists())

    def test_correos_invalidos_repetidos_o_demo_se_rechazan_antes_de_escribir(self):
        casos = [{"correo_delegado": "no-es-un-correo"},
                 {"correo_delegado": "mismo@example.com", "correo_funcionario": "mismo@example.com"},
                 {"correo_coordinador": "x@sgr.demo"}]
        for opciones in casos:
            with self.subTest(opciones=opciones):
                with self.assertRaises(CommandError):
                    self.ejecutar(**opciones)
                self.assertFalse(Usuario.objects.exists())
