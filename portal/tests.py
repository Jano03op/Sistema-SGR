"""Pruebas del portal: cálculo, pautas, actividades, permisos y pantallas por rol."""
import shutil
import tempfile
from datetime import date, timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase, TestCase, override_settings
from django.urls import reverse

from cuentas.validadores import Rol
from indicadores.models import Item, MetaItem, Periodo
from organizacion.models import Cargo, Delegacion

from . import actividades as servicio
from . import cumplimiento as c
from .actividades import ReglaDeNegocio
from .models import Actividad, ParametroSistema, SecuenciaCodigo
from .pautas import PautaInvalida, guardar_pauta

Estado = Actividad.Estado
CLAVE = "Prueba!Segura-73"


class ReglasPurasTests(SimpleTestCase):
    def test_porcentaje_tope_y_meta_cero(self):
        self.assertEqual(c.porcentaje_item(5, 10), Decimal("50"))
        self.assertEqual(c.porcentaje_item(25, 10), Decimal("100"))
        self.assertEqual(c.porcentaje_item(5, 0), Decimal("0"))

    def test_ejemplo_214_de_270(self):
        pct = c.porcentaje_item(214, 270)
        self.assertEqual(c.redondear(pct), 79)
        self.assertEqual(round(c.ponderado_item(25, pct), 2), Decimal("19.81"))
        self.assertEqual(c.nivel(pct), "ambar")

    def test_meta_individual(self):
        self.assertEqual(c.meta_individual(270, 6), Decimal("45"))
        self.assertEqual(c.meta_individual(10, 0), Decimal("10"))

    def test_semaforo_usa_el_valor_redondeado_y_umbral_configurable(self):
        self.assertEqual(c.nivel(79.6), "verde")
        self.assertEqual(c.nivel(79.4), "ambar")
        self.assertEqual(c.nivel(59), "rojo")
        self.assertEqual(c.nivel(85, verde=90, ambar=70), "ambar")


@override_settings(PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"])
class BaseDatos(TestCase):
    @classmethod
    def setUpTestData(cls):
        hoy = date.today()
        cls.periodo = Periodo.objects.create(
            nombre="Trimestre", fecha_inicio=hoy - timedelta(days=30), fecha_fin=hoy + timedelta(days=60), abierto=True
        )
        cls.norte = Delegacion.objects.create(nombre="Norte")
        cls.sur = Delegacion.objects.create(nombre="Sur")
        cls.cargo = Cargo.objects.create(nombre="Analista")

    def usuario(self, correo, rol, delegacion=None, cargo=None, nombre="Ana"):
        return get_user_model().objects.create_user(
            email=correo, password=CLAVE, first_name=nombre, last_name="Pérez", rol=rol,
            delegacion=delegacion, cargo=cargo,
        )

    def pauta(self, delegacion=None, cargo=None, filas=(("Atención", 60, 6), ("Visitas", 40, 12))):
        items = []
        for nombre, peso, objetivo in filas:
            item = Item.objects.create(nombre=nombre, cargo=cargo or self.cargo, delegacion=delegacion or self.norte)
            MetaItem.objects.create(item=item, periodo=self.periodo, objetivo=objetivo, peso=peso)
            items.append(item)
        return items

    def actividad(self, funcionario, item, estado=Estado.EN_CURSO, verificada=False):
        return Actividad.objects.create(
            funcionario=funcionario, creada_por=funcionario, fecha=date.today(), actividad="Trabajo",
            accion="Acción", item=item, estado=estado, verificada=verificada,
        )


class CumplimientoTests(BaseDatos):
    def test_solo_cuentan_finalizadas_y_verificadas(self):
        a, _ = self.pauta()
        f1 = self.usuario("a@t.cl", Rol.FUNCIONARIO, self.norte, self.cargo)
        f2 = self.usuario("b@t.cl", Rol.FUNCIONARIO, self.norte, self.cargo, "Beto")
        for _ in range(3):  # meta individual de «Atención» = 6 / 2 = 3
            self.actividad(f1, a, Estado.FINALIZADO, True)
        self.actividad(f1, a, Estado.FINALIZADO, False)
        self.actividad(f1, a, Estado.EN_REVISION)
        r = c.calcular_funcionario(f1, self.periodo)
        self.assertEqual(r.filas[0].avance, 3)
        self.assertEqual(r.total_entero, 60)
        self.assertEqual(c.calcular_funcionario(f2, self.periodo).total_entero, 0)

    def test_aprobadas_de_cumple_el_contrato(self):
        a, _ = self.pauta()
        f = self.usuario("a@t.cl", Rol.FUNCIONARIO, self.norte, self.cargo)
        ok = self.actividad(f, a, Estado.FINALIZADO, True)
        self.actividad(f, a, Estado.FINALIZADO, False)
        self.assertEqual(list(Actividad.aprobadas_de(f, a, self.periodo)), [ok])

    def test_actividad_desactivada_no_cuenta(self):
        a, _ = self.pauta()
        f = self.usuario("a@t.cl", Rol.FUNCIONARIO, self.norte, self.cargo)
        act = self.actividad(f, a, Estado.FINALIZADO, True)
        act.activa = False
        act.save()
        self.assertEqual(c.calcular_funcionario(f, self.periodo).total_entero, 0)

    def test_cargo_suma_funcionarios_y_delegacion_promedia(self):
        a, _ = self.pauta(filas=(("Atención", 100, 2),))
        f1 = self.usuario("a@t.cl", Rol.FUNCIONARIO, self.norte, self.cargo)
        self.usuario("b@t.cl", Rol.FUNCIONARIO, self.norte, self.cargo, "Beto")
        self.actividad(f1, a, Estado.FINALIZADO, True)
        self.assertEqual(c.calcular_cargo(self.norte, self.cargo, self.periodo).filas[0].avance, 1)
        # meta individual = 2 / 2 = 1: f1 llega al 100%, f2 al 0% -> promedio 50
        res = c.calcular_delegacion(self.norte, self.periodo)
        self.assertEqual(c.redondear(c.total_delegacion(res)), 50)

    def test_funcionario_inactivo_no_entra(self):
        self.pauta()
        f1 = self.usuario("a@t.cl", Rol.FUNCIONARIO, self.norte, self.cargo)
        f2 = self.usuario("b@t.cl", Rol.FUNCIONARIO, self.norte, self.cargo, "Beto")
        f2.is_active = False
        f2.save()
        self.assertEqual(c.calcular_cargo(self.norte, self.cargo, self.periodo).n_funcionarios, 1)
        self.assertEqual(c.calcular_funcionario(f1, self.periodo).filas[0].meta, 6)


class PautaTests(BaseDatos):
    def filas(self, *datos):
        return [{"nombre": n, "ponderador": p, "meta": m} for n, p, m in datos]

    def test_guarda_items_y_metas_cuando_suma_100(self):
        guardar_pauta(self.norte, self.cargo, self.periodo, self.filas(("Atención", 70, 10), ("Visitas", 30, 4)))
        self.assertEqual(MetaItem.objects.filter(item__delegacion=self.norte, periodo=self.periodo).count(), 2)
        self.assertEqual(Item.objects.get(nombre="Atención", delegacion=self.norte).activo, True)

    def test_rechaza_si_no_suma_100_y_valores_invalidos(self):
        with self.assertRaises(PautaInvalida):
            guardar_pauta(self.norte, self.cargo, self.periodo, self.filas(("Atención", 70, 10), ("Visitas", 20, 4)))
        with self.assertRaises(PautaInvalida):
            guardar_pauta(self.norte, self.cargo, self.periodo, self.filas(("Atención", 100, 0)))
        with self.assertRaises(PautaInvalida):
            guardar_pauta(self.norte, self.cargo, self.periodo, self.filas(("Atención", 50, 3), ("atención", 50, 3)))
        self.assertFalse(MetaItem.objects.exists())

    def test_periodo_cerrado_no_se_modifica(self):
        cerrado = Periodo.objects.create(nombre="Viejo", fecha_inicio=date(2020, 1, 1), fecha_fin=date(2020, 3, 31), abierto=False)
        with self.assertRaises(PautaInvalida):
            guardar_pauta(self.norte, self.cargo, cerrado, self.filas(("Atención", 100, 5)))

    def test_reemplaza_y_desactiva_los_items_que_salen(self):
        self.pauta()
        guardar_pauta(self.norte, self.cargo, self.periodo, self.filas(("Atención", 100, 9)))
        self.assertEqual(MetaItem.objects.filter(item__delegacion=self.norte).count(), 1)
        self.assertFalse(Item.objects.get(nombre="Visitas", delegacion=self.norte).activo)

    def test_pauta_de_una_delegacion_no_toca_a_la_otra(self):
        self.pauta(self.sur)
        guardar_pauta(self.norte, self.cargo, self.periodo, self.filas(("Atención", 100, 9)))
        self.assertEqual(MetaItem.objects.filter(item__delegacion=self.sur).count(), 2)


class ActividadesTests(BaseDatos):
    def setUp(self):
        self.atencion, self.visitas = self.pauta()
        self.func = self.usuario("f@t.cl", Rol.FUNCIONARIO, self.norte, self.cargo)
        self.delegado = self.usuario("d@t.cl", Rol.DELEGADO, self.norte, nombre="Dora")
        self.datos = {"fecha": date.today(), "actividad": "Visita", "accion": "Reunión", "item": self.atencion}

    def test_funcionario_crea_en_curso_con_codigo_unico(self):
        a = servicio.crear_actividad(self.func, self.datos)
        b = servicio.crear_actividad(self.func, self.datos)
        self.assertEqual((a.estado, a.numero, b.numero), (Estado.EN_CURSO, 1, 2))
        self.assertRegex(a.codigo, r"^SGR-\d{4}-\d{3}$")
        self.assertNotEqual(a.codigo, b.codigo)
        self.assertEqual(a.periodo, self.periodo)
        self.assertEqual(SecuenciaCodigo.objects.get().ultimo, 2)

    def test_item_debe_ser_del_cargo_y_la_delegacion(self):
        ajeno = Item.objects.create(nombre="Otro", cargo=self.cargo, delegacion=self.sur)
        with self.assertRaises(ReglaDeNegocio):
            servicio.crear_actividad(self.func, {**self.datos, "item": ajeno})

    def test_delegado_asigna_solo_en_su_delegacion(self):
        a = servicio.crear_actividad(self.delegado, self.datos, asignado=self.func)
        self.assertEqual((a.funcionario, a.creada_por, a.estado), (self.func, self.delegado, Estado.POR_HACER))
        self.assertTrue(self.func.avisos_portal.exists())
        ajeno = self.usuario("x@t.cl", Rol.FUNCIONARIO, self.sur, self.cargo, "Xavier")
        with self.assertRaises(ReglaDeNegocio):
            servicio.crear_actividad(self.delegado, self.datos, asignado=ajeno)
        with self.assertRaises(ReglaDeNegocio):
            servicio.crear_actividad(self.delegado, self.datos)

    def test_editar_pasa_de_por_hacer_a_en_curso_y_solo_el_dueno(self):
        a = servicio.crear_actividad(self.delegado, self.datos, asignado=self.func)
        with self.assertRaises(ReglaDeNegocio):
            servicio.editar_actividad(self.delegado, a, self.datos)
        servicio.editar_actividad(self.func, a, self.datos)
        a.refresh_from_db()
        self.assertEqual(a.estado, Estado.EN_CURSO)

    def test_evidencia_pasa_a_revision_y_bloquea(self):
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp, True)
        with override_settings(MEDIA_ROOT=tmp):
            a = servicio.crear_actividad(self.func, self.datos)
            servicio.subir_evidencia(self.func, a, SimpleUploadedFile("f.png", b"x", content_type="image/png"), "nota")
            a.refresh_from_db()
            self.assertEqual(a.estado, Estado.EN_REVISION)
            self.assertTrue(self.delegado.avisos_portal.exists())
            with self.assertRaises(ReglaDeNegocio):
                servicio.editar_actividad(self.func, a, self.datos)
            with self.assertRaises(ReglaDeNegocio):
                servicio.alternar_tubo(self.func, a)

    def test_evidencia_rechaza_formato_y_tamano(self):
        a = servicio.crear_actividad(self.func, self.datos)
        with self.assertRaises(ReglaDeNegocio):
            servicio.subir_evidencia(self.func, a, SimpleUploadedFile("x.exe", b"x"))
        with self.assertRaises(ReglaDeNegocio):
            servicio.subir_evidencia(self.func, a, SimpleUploadedFile("g.png", b"0" * (6 * 1024 * 1024)))

    def test_validacion_aprueba_cuenta_y_rechazo_pide_motivo(self):
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp, True)
        with override_settings(MEDIA_ROOT=tmp):
            a = servicio.crear_actividad(self.func, self.datos)
            servicio.subir_evidencia(self.func, a, SimpleUploadedFile("f.png", b"x", content_type="image/png"))
            with self.assertRaises(ReglaDeNegocio):
                servicio.revisar_actividad(self.func, a, True)  # no se autoaprueba
            otro = self.usuario("o@t.cl", Rol.DELEGADO, self.sur, nombre="Olga")
            with self.assertRaises(ReglaDeNegocio):
                servicio.revisar_actividad(otro, a, True)  # delegado de otra delegación
            with self.assertRaises(ReglaDeNegocio):
                servicio.revisar_actividad(self.delegado, a, False, "")
            servicio.revisar_actividad(self.delegado, a, True)
            a.refresh_from_db()
            self.assertEqual((a.estado, a.verificada, a.verificada_por), (Estado.FINALIZADO, True, self.delegado))
            self.assertEqual(c.calcular_funcionario(self.func, self.periodo).filas[0].avance, 1)

    def test_rechazo_vuelve_a_en_curso(self):
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp, True)
        with override_settings(MEDIA_ROOT=tmp):
            a = servicio.crear_actividad(self.func, self.datos)
            servicio.subir_evidencia(self.func, a, SimpleUploadedFile("f.png", b"x", content_type="image/png"))
            servicio.revisar_actividad(self.delegado, a, False, "Foto ilegible")
            a.refresh_from_db()
            self.assertEqual((a.estado, a.verificada), (Estado.EN_CURSO, False))

    def test_tubo_muestra_actividades_de_todos(self):
        otro = self.usuario("o@t.cl", Rol.FUNCIONARIO, self.sur, self.cargo, "Olga")
        item_sur = Item.objects.create(nombre="Sur1", cargo=self.cargo, delegacion=self.sur)
        a = servicio.crear_actividad(self.func, {**self.datos, "tubo": True})
        b = servicio.crear_actividad(otro, {**self.datos, "item": item_sur, "tubo": True})
        servicio.crear_actividad(otro, {**self.datos, "item": item_sur})
        self.assertEqual({x.pk for x in servicio.actividades_del_tubo()}, {a.pk, b.pk})


class PortalWebTests(BaseDatos):
    def setUp(self):
        self.pauta()
        self.func = self.usuario("f@t.cl", Rol.FUNCIONARIO, self.norte, self.cargo)
        self.delegado = self.usuario("d@t.cl", Rol.DELEGADO, self.norte, nombre="Dora")
        self.coord = self.usuario("c@t.cl", Rol.COORDINADOR, nombre="Cata")
        self.admin = self.usuario("a@t.cl", Rol.ADMINISTRADOR, nombre="Adela")

    def entrar(self, usuario):
        self.client.force_login(usuario)

    def test_anonimo_va_al_login(self):
        r = self.client.get(reverse("portal:tubo"))
        self.assertEqual(r.status_code, 302)
        self.assertIn("/login/", r.url)

    def test_otro_rol_recibe_403(self):
        self.entrar(self.func)
        for nombre in ("dashboard", "ponderaciones", "validacion", "delegaciones", "panel_admin"):
            self.assertEqual(self.client.get(reverse(f"portal:{nombre}")).status_code, 403, nombre)
        self.client.logout()
        self.entrar(self.coord)
        for nombre in ("perfil", "actividades", "dashboard", "panel_admin"):
            self.assertEqual(self.client.get(reverse(f"portal:{nombre}")).status_code, 403, nombre)

    def test_cada_rol_ve_sus_pantallas(self):
        paginas = {
            self.func: ["perfil", "actividades", "actividad_nueva", "tubo"],
            self.delegado: ["dashboard", "ponderaciones", "validacion", "actividades", "actividad_nueva", "tubo"],
            self.coord: ["delegaciones", "tubo"],
            self.admin: ["panel_admin", "delegaciones", "tubo"],
        }
        for usuario, nombres in paginas.items():
            self.entrar(usuario)
            for nombre in nombres:
                r = self.client.get(reverse(f"portal:{nombre}"))
                self.assertEqual(r.status_code, 200, f"{usuario.rol}:{nombre}")
            self.client.logout()

    def test_inicio_redirige_segun_rol(self):
        destinos = {self.func: "portal:perfil", self.delegado: "portal:dashboard",
                    self.coord: "portal:delegaciones", self.admin: "portal:panel_admin"}
        for usuario, destino in destinos.items():
            self.entrar(usuario)
            self.assertRedirects(self.client.get(reverse("portal:inicio")), reverse(destino), fetch_redirect_response=False)
            self.client.logout()

    def test_detalle_de_delegacion_y_de_funcionario(self):
        self.entrar(self.coord)
        self.assertEqual(self.client.get(reverse("portal:delegacion_detalle", args=[self.norte.pk])).status_code, 200)
        self.client.logout()
        self.entrar(self.delegado)
        self.assertEqual(self.client.get(reverse("portal:funcionario_detalle", args=[self.func.pk])).status_code, 200)
        ajeno = self.usuario("x@t.cl", Rol.FUNCIONARIO, self.sur, self.cargo, "Xavier")
        self.assertEqual(self.client.get(reverse("portal:funcionario_detalle", args=[ajeno.pk])).status_code, 404)

    def test_funcionario_crea_actividad_desde_el_formulario(self):
        self.entrar(self.func)
        item = Item.objects.get(nombre="Atención", delegacion=self.norte)
        r = self.client.post(reverse("portal:actividad_nueva"), {
            "fecha": date.today().isoformat(), "actividad": "Visita", "accion": "Reunión", "item": item.pk, "tubo": "1",
        })
        self.assertRedirects(r, reverse("portal:actividades"), fetch_redirect_response=False)
        self.assertTrue(Actividad.objects.get(funcionario=self.func).ingreso_al_tubo)

    def test_formulario_valida_obligatorios(self):
        self.entrar(self.func)
        r = self.client.post(reverse("portal:actividad_nueva"), {"fecha": "", "actividad": "", "accion": "", "item": "abc"})
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "Campo obligatorio")
        self.assertFalse(Actividad.objects.exists())

    def test_delegado_asigna_actividad_desde_el_formulario(self):
        self.entrar(self.delegado)
        item = Item.objects.get(nombre="Atención", delegacion=self.norte)
        r = self.client.post(reverse("portal:actividad_nueva"), {
            "fecha": date.today().isoformat(), "actividad": "Visita", "accion": "Reunión", "item": item.pk,
            "cargo": self.cargo.pk, "funcionario": self.func.pk,
        })
        self.assertRedirects(r, reverse("portal:actividades"), fetch_redirect_response=False)
        self.assertEqual(Actividad.objects.get().funcionario, self.func)

    def test_delegado_guarda_pauta_desde_la_pantalla(self):
        self.entrar(self.delegado)
        r = self.client.post(reverse("portal:ponderaciones"), {
            "cargo": self.cargo.pk, "nombre": ["Atención", "Visitas"], "ponderador": ["70", "30"], "meta": ["12", "6"],
        })
        self.assertEqual(r.status_code, 200)
        self.assertEqual(MetaItem.objects.get(item__nombre="Atención", item__delegacion=self.norte).peso, 70)
        r = self.client.post(reverse("portal:ponderaciones"), {
            "cargo": self.cargo.pk, "nombre": ["Atención"], "ponderador": ["70"], "meta": ["12"],
        })
        self.assertContains(r, "deben sumar 100")

    def test_delegado_valida_desde_la_pantalla(self):
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp, True)
        with override_settings(MEDIA_ROOT=tmp):
            item = Item.objects.get(nombre="Atención", delegacion=self.norte)
            a = servicio.crear_actividad(self.func, {"fecha": date.today(), "actividad": "X", "accion": "Y", "item": item})
            servicio.subir_evidencia(self.func, a, SimpleUploadedFile("f.png", b"x", content_type="image/png"))
            self.entrar(self.delegado)
            self.assertContains(self.client.get(reverse("portal:validacion")), a.codigo)
            self.client.post(reverse("portal:validar", args=[a.pk]), {"accion": "aprobar"})
            a.refresh_from_db()
            self.assertTrue(a.verificada)

    def test_evidencia_solo_la_ve_quien_corresponde(self):
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp, True)
        with override_settings(MEDIA_ROOT=tmp):
            item = Item.objects.get(nombre="Atención", delegacion=self.norte)
            a = servicio.crear_actividad(self.func, {"fecha": date.today(), "actividad": "X", "accion": "Y", "item": item})
            servicio.subir_evidencia(self.func, a, SimpleUploadedFile("f.png", b"x", content_type="image/png"))
            ajeno = self.usuario("x@t.cl", Rol.FUNCIONARIO, self.sur, self.cargo, "Xavier")
            self.entrar(ajeno)
            self.assertEqual(self.client.get(reverse("portal:evidencia", args=[a.pk])).status_code, 404)
            self.client.logout()
            self.entrar(self.delegado)
            self.assertEqual(self.client.get(reverse("portal:evidencia", args=[a.pk])).status_code, 200)

    def test_compromiso_se_confirma_y_queda_desactualizado_si_cambia_la_pauta(self):
        self.entrar(self.func)
        self.client.post(reverse("portal:compromiso"))
        self.assertContains(self.client.get(reverse("portal:perfil")), "Compromiso confirmado")
        guardar_pauta(self.norte, self.cargo, self.periodo, [{"nombre": "Atención", "ponderador": 100, "meta": 9}])
        self.assertContains(self.client.get(reverse("portal:perfil")), "cambió la pauta")

    def test_administrador_gestiona_periodos_y_parametros(self):
        self.entrar(self.admin)
        r = self.client.post(reverse("portal:periodos"), {
            "accion": "crear", "nombre": "Siguiente",
            "inicio": (date.today() + timedelta(days=100)).isoformat(), "fin": (date.today() + timedelta(days=190)).isoformat(),
        })
        self.assertEqual(r.status_code, 302)
        self.assertTrue(Periodo.objects.filter(nombre="Siguiente", abierto=False).exists())
        siguiente = Periodo.objects.get(nombre="Siguiente")
        self.client.post(reverse("portal:periodos"), {"accion": "abrir", "id": siguiente.pk})
        siguiente.refresh_from_db()
        self.assertFalse(siguiente.abierto)  # ya hay un período abierto
        self.client.post(reverse("portal:parametros"), {"umbral_referencia": "90"})
        self.assertEqual(ParametroSistema.entero("umbral_referencia"), 90)
        self.client.post(reverse("portal:parametros"), {"umbral_referencia": "10"})
        self.assertEqual(ParametroSistema.entero("umbral_referencia"), 90)

    def test_los_menus_enlazan_las_pantallas_del_portal(self):
        casos = {self.func: "portal:perfil", self.delegado: "portal:dashboard",
                 self.coord: "portal:delegaciones", self.admin: "portal:panel_admin"}
        for usuario, nombre in casos.items():
            self.entrar(usuario)
            self.assertContains(self.client.get(reverse("cuentas:inicio")), reverse(nombre))
            self.client.logout()
