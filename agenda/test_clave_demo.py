"""Usuarios de demostración con una contraseña indicada por quien los crea (--clave)."""
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory

from django.contrib.auth import authenticate
from django.core.management import CommandError, call_command
from django.test import TestCase, override_settings

from cuentas.models import Usuario

CLAVE = "SGRDEMO_2026v1"
CUENTAS = ("administrador@sgr.demo", "coordinador@sgr.demo", "delegado.centro@sgr.demo", "funcionario.centro@sgr.demo")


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

    def test_la_clave_indicada_sirve_para_los_cuatro_roles(self):
        salida = self.ejecutar(clave=CLAVE)
        self.assertIn(f"CONTRASEÑA DE TODAS LAS CUENTAS: {CLAVE}", salida)
        for correo in CUENTAS:
            self.assertIsNotNone(authenticate(username=correo, password=CLAVE), correo)

    def test_sin_la_opcion_sigue_siendo_aleatoria(self):
        self.ejecutar()
        for correo in CUENTAS:
            self.assertIsNone(authenticate(username=correo, password=CLAVE), correo)

    def test_una_clave_debil_se_rechaza_antes_de_escribir(self):
        for debil in ("123", "12345678", "password"):
            with self.subTest(clave=debil):
                with self.assertRaises(CommandError):
                    self.ejecutar(clave=debil)
                self.assertFalse(Usuario.objects.exists())
