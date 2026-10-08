"""Contrato de autoridad de producto, independiente de privilegios técnicos."""

from importlib import import_module
from types import SimpleNamespace

from django.contrib.auth.models import AnonymousUser
from django.core.exceptions import PermissionDenied
from django.test import SimpleTestCase

from .validadores import Rol


class PruebasPermisos(SimpleTestCase):
    def politica(self, nombre):
        try:
            modulo = import_module("cuentas.permisos")
        except ModuleNotFoundError as error:
            if error.name != "cuentas.permisos":
                raise
            self.fail("Falta la política de autorización cuentas.permisos.")
        funcion = getattr(modulo, nombre, None)
        self.assertTrue(callable(funcion), f"Falta la política {nombre}.")
        return funcion

    def usuario(self, **cambios):
        datos = dict(is_authenticated=True, is_active=True, rol=Rol.SUPERADMIN,
                     is_staff=False, is_superuser=False)
        datos.update(cambios)
        return SimpleNamespace(**datos)

    def test_superadmin_activo_no_necesita_banderas_tecnicas(self):
        self.assertIs(self.politica("es_superadmin")(self.usuario()), True)

    def test_roles_restantes_no_reciben_autoridad_tecnica(self):
        politica = self.politica("es_superadmin")
        for rol in (Rol.COORDINADOR, Rol.DELEGADO, Rol.FUNCIONARIO, "", "Administrador"):
            with self.subTest(rol=rol):
                self.assertIs(politica(self.usuario(rol=rol, is_staff=True,
                                                   is_superuser=True)), False)

    def test_inactivo_y_no_autenticado_no_tienen_autoridad(self):
        politica = self.politica("es_superadmin")
        for cambios in ({"is_active": False}, {"is_authenticated": False}):
            with self.subTest(cambios=cambios):
                self.assertIs(politica(self.usuario(**cambios)), False)

    def test_anonimo_no_tiene_autoridad(self):
        self.assertIs(self.politica("es_superadmin")(AnonymousUser()), False)

    def test_exigir_rechaza_cada_identidad_sin_autoridad(self):
        exigir = self.politica("exigir_superadmin")
        for usuario in (AnonymousUser(), self.usuario(is_active=False),
                        self.usuario(rol=Rol.COORDINADOR)):
            with self.subTest(usuario=usuario):
                with self.assertRaises(PermissionDenied):
                    exigir(usuario)

    def test_exigir_admite_superadmin_activo(self):
        self.politica("exigir_superadmin")(self.usuario())
