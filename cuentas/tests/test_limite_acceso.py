"""Regresión de la corrección DEF-SEG-01: límite de intentos fallidos en /login/."""
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase, override_settings

from cuentas.validadores import Rol

Usuario = get_user_model()
CLAVE = "Prueba!Segura-2026x"


@override_settings(PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"])
class LimiteAccesoTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.usuario = Usuario.objects.create_user(
            email="ana@example.com", password=CLAVE, first_name="Ana", last_name="QA",
            rol=Rol.COORDINADOR, contrasena_temporal=False)
        cls.otro = Usuario.objects.create_user(
            email="beto@example.com", password=CLAVE, first_name="Beto", last_name="QA",
            rol=Rol.COORDINADOR, contrasena_temporal=False)

    def setUp(self):
        cache.clear()

    def fallar(self, correo, veces):
        return [self.client.post("/login/", {"username": correo, "password": "mala"}).status_code
                for _ in range(veces)]

    def test_cuatro_fallos_aun_permiten_ingresar(self):
        self.assertEqual(self.fallar("ana@example.com", 4), [200] * 4)
        r = self.client.post("/login/", {"username": "ana@example.com", "password": CLAVE})
        self.assertEqual(r.status_code, 302)

    def test_quinto_fallo_bloquea_incluso_con_clave_correcta(self):
        self.fallar("ana@example.com", 5)
        r = self.client.post("/login/", {"username": "ana@example.com", "password": CLAVE})
        self.assertEqual(r.status_code, 429)
        self.assertContains(r, "Demasiados intentos fallidos", status_code=429)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_bloqueo_normaliza_mayusculas_y_espacios(self):
        self.fallar("  ANA@example.com ", 5)
        r = self.client.post("/login/", {"username": "ana@example.com", "password": CLAVE})
        self.assertEqual(r.status_code, 429)

    def test_bloqueo_no_afecta_a_otra_cuenta(self):
        self.fallar("ana@example.com", 5)
        r = self.client.post("/login/", {"username": "beto@example.com", "password": CLAVE})
        self.assertEqual(r.status_code, 302)

    def test_ingreso_correcto_reinicia_el_contador(self):
        self.fallar("ana@example.com", 4)
        self.client.post("/login/", {"username": "ana@example.com", "password": CLAVE})
        self.client.post("/cuentas/salir/")
        self.assertEqual(self.fallar("ana@example.com", 4), [200] * 4)
        r = self.client.post("/login/", {"username": "ana@example.com", "password": CLAVE})
        self.assertEqual(r.status_code, 302)

    def test_bloqueo_expira(self):
        from django.test import RequestFactory
        from cuentas import limite_acceso
        self.fallar("ana@example.com", 5)
        peticion = RequestFactory().post("/login/")  # REMOTE_ADDR 127.0.0.1, igual que el cliente
        cache.delete(limite_acceso._clave(peticion, "ana@example.com"))  # simula el vencimiento
        r = self.client.post("/login/", {"username": "ana@example.com", "password": CLAVE})
        self.assertEqual(r.status_code, 302)

    def test_sesion_de_jornada(self):
        from django.conf import settings
        self.assertEqual(settings.SESSION_COOKIE_AGE, 8 * 3600)
        self.assertTrue(settings.SESSION_EXPIRE_AT_BROWSER_CLOSE)


@override_settings(
    PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"],
    CACHES={"default": {"BACKEND": "django.core.cache.backends.db.DatabaseCache",
                        "LOCATION": "sgr_cache_prueba"}},
)
class LimiteAccesoCacheProduccionTests(TestCase):
    """Con la caché de producción (DatabaseCache) el bloqueo debe durar 15 minutos, no 5."""

    @classmethod
    def setUpTestData(cls):
        Usuario.objects.create_user(
            email="ana@example.com", password=CLAVE, first_name="Ana", last_name="QA",
            rol=Rol.COORDINADOR, contrasena_temporal=False)

    def setUp(self):
        from django.core.management import call_command
        call_command("createcachetable", verbosity=0)

    def test_bloqueo_dura_quince_minutos_con_databasecache(self):
        from datetime import timedelta, timezone as dt_timezone
        from django.db import connection
        from django.utils import timezone
        for _ in range(5):
            self.client.post("/login/", {"username": "ana@example.com", "password": "mala"})
        with connection.cursor() as c:
            c.execute("SELECT expires FROM sgr_cache_prueba")
            vence = c.fetchone()[0]
        if isinstance(vence, str):
            from django.utils.dateparse import parse_datetime
            vence = parse_datetime(vence)
        if timezone.is_naive(vence):
            vence = vence.replace(tzinfo=dt_timezone.utc)
        self.assertGreater(vence - timezone.now(), timedelta(minutes=14))
        r = self.client.post("/login/", {"username": "ana@example.com", "password": CLAVE})
        self.assertEqual(r.status_code, 429)
