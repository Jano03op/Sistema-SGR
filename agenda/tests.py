"""Pruebas de la agenda: cálculo, pautas, actividades (sobre los modelos del equipo), permisos y pantallas."""
import io
import shutil
import tempfile
from datetime import date, timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase, TestCase, override_settings
from django.urls import reverse
from PIL import Image

from actividades.models import Actividad, Evidencia
from cuentas.validadores import Rol
from indicadores.models import Item, MetaItem, Periodo
from organizacion.models import Cargo, Delegacion

from . import actividades as servicio
from . import cumplimiento as c
from .actividades import ReglaDeNegocio
from .models import Aviso, DatosActividad, ParametroSistema
from .pautas import PautaInvalida, guardar_pauta

CLAVE = "Prueba!Segura-73"


def imagen(nombre="foto.png"):
    buffer = io.BytesIO()
    Image.new("RGB", (4, 4), "red").save(buffer, "PNG")
    return SimpleUploadedFile(nombre, buffer.getvalue(), content_type="image/png")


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
    def setUpClass(cls):
        super().setUpClass()
        carpeta = tempfile.mkdtemp()
        cls.addClassCleanup(shutil.rmtree, carpeta, ignore_errors=True)
        cls.enterClassContext(override_settings(MEDIA_ROOT=carpeta))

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

    def actividad(self, funcionario, item, **cambios):
        datos = dict(funcionario=funcionario, item=item, fecha=date.today(), descripcion="Trabajo", accion="Acción")
        datos.update(cambios)
        return Actividad.objects.create(**datos)

    def aprobada(self, funcionario, item, delegado):
        a = self.actividad(funcionario, item)
        ev = Evidencia.objects.create(actividad=a, archivo=imagen())
        ev.aprobar(delegado)
        return a


class CumplimientoTests(BaseDatos):
    def setUp(self):
        self.atencion, self.visitas = self.pauta()
        self.delegado = self.usuario("d@t.cl", Rol.DELEGADO, self.norte, nombre="Dora")
        self.f1 = self.usuario("a@t.cl", Rol.FUNCIONARIO, self.norte, self.cargo)
        self.f2 = self.usuario("b@t.cl", Rol.FUNCIONARIO, self.norte, self.cargo, "Beto")

    def test_solo_cuentan_las_evidencias_aprobadas(self):
        for _ in range(3):  # meta individual de «Atención» = 6 / 2 = 3
            self.aprobada(self.f1, self.atencion, self.delegado)
        pendiente = self.actividad(self.f1, self.atencion)
        Evidencia.objects.create(actividad=pendiente, archivo=imagen())
        self.actividad(self.f1, self.atencion)  # sin evidencia
        r = c.calcular_funcionario(self.f1, self.periodo)
        self.assertEqual(r.filas[0].avance, 3)
        self.assertEqual(r.total_entero, 60)
        self.assertEqual(c.calcular_funcionario(self.f2, self.periodo).total_entero, 0)

    def test_coincide_con_aprobadas_de_del_equipo(self):
        a = self.aprobada(self.f1, self.atencion, self.delegado)
        self.actividad(self.f1, self.atencion)
        self.assertEqual(list(Actividad.aprobadas_de(self.f1, self.atencion, self.periodo)), [a])
        self.assertEqual(c.calcular_funcionario(self.f1, self.periodo).filas[0].avance, 1)

    def test_actividad_desactivada_no_cuenta(self):
        a = self.aprobada(self.f1, self.atencion, self.delegado)
        DatosActividad.objects.create(actividad=a, desactivada=True)
        self.assertEqual(c.calcular_funcionario(self.f1, self.periodo).total_entero, 0)

    def test_cargo_suma_funcionarios_y_delegacion_promedia(self):
        for _ in range(3):
            self.aprobada(self.f1, self.atencion, self.delegado)
        self.assertEqual(c.calcular_cargo(self.norte, self.cargo, self.periodo).filas[0].avance, 3)
        res = c.calcular_delegacion(self.norte, self.periodo)
        self.assertEqual(c.redondear(c.total_delegacion(res)), 30)  # f1 = 60, f2 = 0

    def test_funcionario_inactivo_no_entra(self):
        self.f2.is_active = False
        self.f2.save()
        self.assertEqual(c.calcular_cargo(self.norte, self.cargo, self.periodo).n_funcionarios, 1)
        self.assertEqual(c.calcular_funcionario(self.f1, self.periodo).filas[0].meta, 6)


class PautaTests(BaseDatos):
    def filas(self, *datos):
        return [{"nombre": n, "ponderador": p, "meta": m} for n, p, m in datos]

    def test_guarda_items_y_metas_cuando_suma_100(self):
        guardar_pauta(self.norte, self.cargo, self.periodo, self.filas(("Atención", 70, 10), ("Visitas", 30, 4)))
        self.assertEqual(MetaItem.objects.filter(item__delegacion=self.norte, periodo=self.periodo).count(), 2)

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

    def test_funcionario_crea_en_curso_con_el_codigo_del_equipo(self):
        a = servicio.crear_actividad(self.func, self.datos)
        self.assertRegex(a.codigo, r"^ACT-\d{4}-\d{6}$")
        self.assertEqual(servicio.VistaActividad(a).estado, servicio.EN_CURSO)

    def test_las_reglas_del_modelo_llegan_como_errores_por_campo(self):
        with self.assertRaises(ReglaDeNegocio) as ctx:
            servicio.crear_actividad(self.func, {**self.datos, "fecha": date.today() + timedelta(days=300)})
        self.assertIn("fecha", ctx.exception.campos)
        with self.assertRaises(ReglaDeNegocio) as ctx:
            servicio.crear_actividad(self.func, {**self.datos, "fono": "abc"})
        self.assertIn("fono", ctx.exception.campos)

    def test_item_debe_ser_del_cargo_y_la_delegacion(self):
        ajeno = Item.objects.create(nombre="Otro", cargo=self.cargo, delegacion=self.sur)
        with self.assertRaises(ReglaDeNegocio):
            servicio.crear_actividad(self.func, {**self.datos, "item": ajeno})

    def test_delegado_asigna_solo_en_su_delegacion(self):
        a = servicio.crear_actividad(self.delegado, self.datos, asignado=self.func)
        vista = servicio.VistaActividad(a)
        self.assertEqual((a.funcionario, vista.estado, vista.asignada_por), (self.func, servicio.POR_HACER, self.delegado))
        self.assertTrue(self.func.avisos_agenda.exists())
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
        self.assertEqual(servicio.VistaActividad(Actividad.objects.get(pk=a.pk)).estado, servicio.EN_CURSO)

    def test_evidencia_pasa_a_revision_avisa_y_bloquea(self):
        a = servicio.crear_actividad(self.func, self.datos)
        servicio.subir_evidencia(self.func, a, imagen(), "nota")
        a = Actividad.objects.get(pk=a.pk)
        self.assertEqual(servicio.VistaActividad(a).estado, servicio.EN_REVISION)
        self.assertTrue(Aviso.objects.filter(destinatario=self.delegado, actividad=a).exists())
        with self.assertRaises(ReglaDeNegocio):
            servicio.editar_actividad(self.func, a, self.datos)
        with self.assertRaises(ReglaDeNegocio):
            servicio.alternar_tubo(self.func, a)
        with self.assertRaises(ReglaDeNegocio):
            servicio.subir_evidencia(self.func, a, imagen())  # ya está en revisión

    def test_evidencia_rechaza_formato_tamano_y_archivos_que_no_son_imagen(self):
        a = servicio.crear_actividad(self.func, self.datos)
        with self.assertRaises(ReglaDeNegocio):
            servicio.subir_evidencia(self.func, a, SimpleUploadedFile("x.exe", b"x"))
        with self.assertRaises(ReglaDeNegocio):
            servicio.subir_evidencia(self.func, a, SimpleUploadedFile("falsa.png", b"no soy una imagen"))
        grande = SimpleUploadedFile("g.png", imagen().read() + b"0" * (6 * 1024 * 1024), content_type="image/png")
        with self.assertRaises(ReglaDeNegocio):
            servicio.subir_evidencia(self.func, a, grande)
        self.assertFalse(Evidencia.objects.exists())

    def test_validacion_aprueba_y_cuenta_para_el_avance(self):
        a = servicio.crear_actividad(self.func, self.datos)
        servicio.subir_evidencia(self.func, a, imagen())
        with self.assertRaises(ReglaDeNegocio):
            servicio.revisar_actividad(self.func, a, True)  # no se autoaprueba
        otro = self.usuario("o@t.cl", Rol.DELEGADO, self.sur, nombre="Olga")
        with self.assertRaises(ReglaDeNegocio):
            servicio.revisar_actividad(otro, a, True)  # delegado de otra delegación
        with self.assertRaises(ReglaDeNegocio):
            servicio.revisar_actividad(self.delegado, a, False, "")  # el rechazo exige motivo
        servicio.revisar_actividad(self.delegado, a, True)
        a = Actividad.objects.get(pk=a.pk)
        self.assertEqual(servicio.VistaActividad(a).estado, servicio.FINALIZADO)
        self.assertEqual(c.calcular_funcionario(self.func, self.periodo).filas[0].avance, 1)
        self.assertTrue(Aviso.objects.filter(destinatario=self.func, mensaje__contains="aprobada").exists())

    def test_rechazo_vuelve_a_en_curso_y_se_corrige_con_otra_foto(self):
        a = servicio.crear_actividad(self.func, self.datos)
        servicio.subir_evidencia(self.func, a, imagen())
        servicio.revisar_actividad(self.delegado, a, False, "Foto ilegible")
        a = Actividad.objects.get(pk=a.pk)
        vista = servicio.VistaActividad(a)
        self.assertEqual((vista.estado, vista.rechazada, vista.resultado), (servicio.EN_CURSO, True, "Rechazada: Foto ilegible"))
        servicio.subir_evidencia(self.func, a, imagen("nueva.png"))
        self.assertEqual(servicio.VistaActividad(Actividad.objects.get(pk=a.pk)).estado, servicio.EN_REVISION)

    def test_tubo_solo_muestra_lo_marcado_y_se_puede_alternar(self):
        otro = self.usuario("o@t.cl", Rol.FUNCIONARIO, self.sur, self.cargo, "Olga")
        item_sur = Item.objects.create(nombre="Sur1", cargo=self.cargo, delegacion=self.sur)
        a = servicio.crear_actividad(self.func, {**self.datos, "tubo": True})
        b = servicio.crear_actividad(otro, {**self.datos, "item": item_sur, "tubo": True})
        servicio.crear_actividad(otro, {**self.datos, "item": item_sur})
        self.assertEqual({v.pk for v in servicio.actividades_del_tubo()}, {a.pk, b.pk})
        servicio.alternar_tubo(self.func, a)
        self.assertEqual({v.pk for v in servicio.actividades_del_tubo()}, {b.pk})
        self.assertEqual([v.pk for v in servicio.actividades_del_tubo(estado=servicio.EN_CURSO)], [b.pk])

    def test_desactivar_oculta_la_actividad_pero_no_una_aprobada(self):
        a = servicio.crear_actividad(self.func, self.datos)
        servicio.desactivar_actividad(self.func, a)
        self.assertEqual(servicio.actividades_de(self.func), [])
        b = self.aprobada(self.func, self.atencion, self.delegado)
        with self.assertRaises(ReglaDeNegocio):
            servicio.desactivar_actividad(self.func, b)


class PortalWebTests(BaseDatos):
    def setUp(self):
        self.atencion, self.visitas = self.pauta()
        self.func = self.usuario("f@t.cl", Rol.FUNCIONARIO, self.norte, self.cargo)
        self.delegado = self.usuario("d@t.cl", Rol.DELEGADO, self.norte, nombre="Dora")
        self.coord = self.usuario("c@t.cl", Rol.COORDINADOR, nombre="Cata")
        self.admin = self.usuario("a@t.cl", Rol.ADMINISTRADOR, nombre="Adela")

    def entrar(self, usuario):
        self.client.force_login(usuario)

    def test_anonimo_va_al_login(self):
        r = self.client.get(reverse("agenda:tubo"))
        self.assertEqual(r.status_code, 302)
        self.assertIn("/login/", r.url)

    def test_otro_rol_recibe_403(self):
        self.entrar(self.func)
        for nombre in ("dashboard", "ponderaciones", "validacion", "delegaciones", "panel_admin"):
            self.assertEqual(self.client.get(reverse(f"agenda:{nombre}")).status_code, 403, nombre)
        self.client.logout()
        self.entrar(self.coord)
        for nombre in ("perfil", "actividades", "dashboard", "panel_admin"):
            self.assertEqual(self.client.get(reverse(f"agenda:{nombre}")).status_code, 403, nombre)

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
                self.assertEqual(self.client.get(reverse(f"agenda:{nombre}")).status_code, 200, f"{usuario.rol}:{nombre}")
            self.client.logout()

    def test_inicio_redirige_segun_rol(self):
        destinos = {self.func: "agenda:perfil", self.delegado: "agenda:dashboard",
                    self.coord: "agenda:delegaciones", self.admin: "agenda:panel_admin"}
        for usuario, destino in destinos.items():
            self.entrar(usuario)
            self.assertRedirects(self.client.get(reverse("agenda:inicio")), reverse(destino), fetch_redirect_response=False)
            self.client.logout()

    def test_detalle_de_delegacion_y_de_funcionario(self):
        self.entrar(self.coord)
        self.assertEqual(self.client.get(reverse("agenda:delegacion_detalle", args=[self.norte.pk])).status_code, 200)
        self.client.logout()
        self.entrar(self.delegado)
        self.assertEqual(self.client.get(reverse("agenda:funcionario_detalle", args=[self.func.pk])).status_code, 200)
        ajeno = self.usuario("x@t.cl", Rol.FUNCIONARIO, self.sur, self.cargo, "Xavier")
        self.assertEqual(self.client.get(reverse("agenda:funcionario_detalle", args=[ajeno.pk])).status_code, 404)

    def test_funcionario_crea_actividad_y_sube_evidencia_desde_las_pantallas(self):
        self.entrar(self.func)
        r = self.client.post(reverse("agenda:actividad_nueva"), {
            "fecha": date.today().isoformat(), "actividad": "Visita", "accion": "Reunión",
            "item": self.atencion.pk, "tubo": "1", "fono": "+56912345678",
        })
        self.assertRedirects(r, reverse("agenda:actividades"), fetch_redirect_response=False)
        a = Actividad.objects.get(funcionario=self.func)
        self.assertTrue(a.ingresa_agenda)
        r = self.client.post(reverse("agenda:actividad_evidencia", args=[a.pk]), {"archivo": imagen(), "observacion": "ok"})
        self.assertRedirects(r, reverse("agenda:actividades"), fetch_redirect_response=False)
        self.assertEqual(a.evidencia.estado, Evidencia.Estado.PENDIENTE)
        self.assertContains(self.client.get(reverse("agenda:actividades")), "En revisión")

    def test_formulario_valida_obligatorios_y_telefono(self):
        self.entrar(self.func)
        r = self.client.post(reverse("agenda:actividad_nueva"), {"fecha": "", "actividad": "", "accion": "", "item": "abc"})
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "Campo obligatorio")
        r = self.client.post(reverse("agenda:actividad_nueva"), {
            "fecha": date.today().isoformat(), "actividad": "X", "accion": "Y", "item": self.atencion.pk, "fono": "abc",
        })
        self.assertContains(r, "teléfono válido")
        self.assertFalse(Actividad.objects.exists())

    def test_delegado_asigna_actividad_desde_el_formulario(self):
        self.entrar(self.delegado)
        r = self.client.post(reverse("agenda:actividad_nueva"), {
            "fecha": date.today().isoformat(), "actividad": "Visita", "accion": "Reunión", "item": self.atencion.pk,
            "cargo": self.cargo.pk, "funcionario": self.func.pk,
        })
        self.assertRedirects(r, reverse("agenda:actividades"), fetch_redirect_response=False)
        self.assertEqual(Actividad.objects.get().funcionario, self.func)
        self.assertContains(self.client.get(reverse("agenda:actividades")), "Por hacer")

    def test_delegado_guarda_pauta_desde_la_pantalla(self):
        self.entrar(self.delegado)
        r = self.client.post(reverse("agenda:ponderaciones"), {
            "cargo": self.cargo.pk, "nombre": ["Atención", "Visitas"], "ponderador": ["70", "30"], "meta": ["12", "6"],
        })
        self.assertEqual(r.status_code, 200)
        self.assertEqual(MetaItem.objects.get(item__nombre="Atención", item__delegacion=self.norte).peso, 70)
        r = self.client.post(reverse("agenda:ponderaciones"), {
            "cargo": self.cargo.pk, "nombre": ["Atención"], "ponderador": ["70"], "meta": ["12"],
        })
        self.assertContains(r, "deben sumar 100")

    def test_delegado_valida_desde_la_pantalla(self):
        a = self.actividad(self.func, self.atencion)
        Evidencia.objects.create(actividad=a, archivo=imagen())
        self.entrar(self.delegado)
        self.assertContains(self.client.get(reverse("agenda:validacion")), a.codigo)
        self.client.post(reverse("agenda:validar", args=[a.pk]), {"accion": "aprobar"})
        self.assertEqual(Actividad.objects.get(pk=a.pk).evidencia.estado, Evidencia.Estado.APROBADA)
        self.assertContains(self.client.get(reverse("agenda:validacion")), "Aprobada")

    def test_evidencia_solo_la_ve_quien_corresponde(self):
        a = self.actividad(self.func, self.atencion)
        Evidencia.objects.create(actividad=a, archivo=imagen())
        ajeno = self.usuario("x@t.cl", Rol.FUNCIONARIO, self.sur, self.cargo, "Xavier")
        self.entrar(ajeno)
        self.assertEqual(self.client.get(reverse("agenda:evidencia", args=[a.pk])).status_code, 404)
        self.client.logout()
        self.entrar(self.delegado)
        self.assertEqual(self.client.get(reverse("agenda:evidencia", args=[a.pk])).status_code, 200)

    def test_compromiso_se_confirma_y_queda_desactualizado_si_cambia_la_pauta(self):
        self.entrar(self.func)
        self.client.post(reverse("agenda:compromiso"))
        self.assertContains(self.client.get(reverse("agenda:perfil")), "Compromiso confirmado")
        guardar_pauta(self.norte, self.cargo, self.periodo, [{"nombre": "Atención", "ponderador": 100, "meta": 9}])
        self.assertContains(self.client.get(reverse("agenda:perfil")), "cambió la pauta")

    def test_administrador_gestiona_periodos_y_parametros(self):
        self.entrar(self.admin)
        r = self.client.post(reverse("agenda:periodos"), {
            "accion": "crear", "nombre": "Siguiente",
            "inicio": (date.today() + timedelta(days=100)).isoformat(), "fin": (date.today() + timedelta(days=190)).isoformat(),
        })
        self.assertEqual(r.status_code, 302)
        siguiente = Periodo.objects.get(nombre="Siguiente")
        self.client.post(reverse("agenda:periodos"), {"accion": "abrir", "id": siguiente.pk})
        siguiente.refresh_from_db()
        self.assertFalse(siguiente.abierto)  # ya hay un período abierto
        self.client.post(reverse("agenda:parametros"), {"umbral_referencia": "90"})
        self.assertEqual(ParametroSistema.entero("umbral_referencia"), 90)
        self.client.post(reverse("agenda:parametros"), {"umbral_referencia": "10"})
        self.assertEqual(ParametroSistema.entero("umbral_referencia"), 90)


class MenusYPermisosDeIndicadoresTests(BaseDatos):
    def setUp(self):
        self.atencion, _ = self.pauta()
        self.otro_item = Item.objects.create(nombre="De Sur", cargo=self.cargo, delegacion=self.sur)
        self.func = self.usuario("f@t.cl", Rol.FUNCIONARIO, self.norte, self.cargo)
        self.delegado = self.usuario("d@t.cl", Rol.DELEGADO, self.norte, nombre="Dora")
        self.coord = self.usuario("c@t.cl", Rol.COORDINADOR, nombre="Cata")
        self.admin = self.usuario("a@t.cl", Rol.ADMINISTRADOR, nombre="Adela")

    def test_anonimo_va_al_login(self):
        for nombre in ("item-list", "meta-list", "periodo-list", "item-create"):
            r = self.client.get(reverse(f"indicadores:{nombre}"))
            self.assertEqual(r.status_code, 302, nombre)
            self.assertIn("/login/", r.url)

    def test_gestion_solo_para_administrador_y_coordinador(self):
        for usuario, esperado in ((self.admin, 200), (self.coord, 200), (self.delegado, 403), (self.func, 403)):
            self.client.force_login(usuario)
            for nombre in ("item-create", "meta-create", "periodo-list", "periodo-create"):
                self.assertEqual(self.client.get(reverse(f"indicadores:{nombre}")).status_code, esperado, f"{usuario.rol}:{nombre}")
            self.client.logout()

    def test_consulta_acotada_a_la_delegacion_del_usuario(self):
        self.client.force_login(self.delegado)
        r = self.client.get(reverse("indicadores:item-list"))
        self.assertContains(r, "Atención")
        self.assertNotContains(r, "De Sur")
        self.client.logout()
        self.client.force_login(self.coord)
        self.assertContains(self.client.get(reverse("indicadores:item-list")), "De Sur")

    def test_el_menu_de_cada_rol_no_tiene_enlaces_vacios_y_el_delegado_no_ve_items(self):
        for usuario in (self.func, self.delegado, self.coord, self.admin):
            self.client.force_login(usuario)
            html = self.client.get(reverse("cuentas:inicio")).content.decode()
            self.assertNotIn('class="l" href="#"', html, usuario.rol)
            self.client.logout()
        self.client.force_login(self.delegado)
        self.assertNotContains(self.client.get(reverse("cuentas:inicio")), reverse("indicadores:item-list"))

    def test_los_menus_enlazan_las_pantallas_de_la_agenda(self):
        casos = {self.func: "agenda:perfil", self.delegado: "agenda:dashboard",
                 self.coord: "agenda:delegaciones", self.admin: "agenda:panel_admin"}
        for usuario, nombre in casos.items():
            self.client.force_login(usuario)
            self.assertContains(self.client.get(reverse("cuentas:inicio")), reverse(nombre))
            self.client.logout()


class TemaTests(BaseDatos):
    def test_login_y_landing_ofrecen_el_selector_de_tema(self):
        for ruta in (reverse("cuentas:login"), reverse("landing")):
            r = self.client.get(ruta)
            self.assertContains(r, 'data-tema="claro"')
            self.assertContains(r, 'data-tema="oscuro"')
            self.assertContains(r, "agenda/tema.css")

    def test_las_pantallas_con_sesion_tambien_lo_ofrecen(self):
        admin = self.usuario("a@t.cl", Rol.ADMINISTRADOR, nombre="Adela")
        self.client.force_login(admin)
        self.assertContains(self.client.get(reverse("agenda:panel_admin")), 'data-tema="oscuro"')


class PaginacionTests(BaseDatos):
    """Las listas largas se muestran de a 20 por página, con números de página."""

    def setUp(self):
        self.atencion, _ = self.pauta()
        self.func = self.usuario("f@t.cl", Rol.FUNCIONARIO, self.norte, self.cargo)
        self.delegado = self.usuario("d@t.cl", Rol.DELEGADO, self.norte, nombre="Dora")
        self.admin = self.usuario("a@t.cl", Rol.ADMINISTRADOR, nombre="Adela")
        Actividad.objects.bulk_create([
            Actividad(funcionario=self.func, item=self.atencion, fecha=date.today(), descripcion=f"Tarea {i:03d}",
                      codigo=f"ACT-2026-{i:06d}", ingresa_agenda=True)
            for i in range(1, 46)
        ])

    def test_mis_actividades_muestra_20_por_pagina_con_numeracion(self):
        self.client.force_login(self.func)
        r = self.client.get(reverse("agenda:actividades"))
        self.assertEqual(len(r.context["actividades"]), 20)
        self.assertContains(r, "Mostrando 1–20 de 45 actividades")
        self.assertEqual(r.context["actividades"][0].numero, 45)  # la más nueva primero
        r3 = self.client.get(reverse("agenda:actividades"), {"pagina": 3})
        self.assertEqual([a.numero for a in r3.context["actividades"]], [5, 4, 3, 2, 1])
        invalida = self.client.get(reverse("agenda:actividades"), {"pagina": "xyz"})
        self.assertEqual(len(invalida.context["actividades"]), 20)

    def test_el_tubo_pagina_y_conserva_los_filtros(self):
        self.client.force_login(self.admin)
        r = self.client.get(reverse("agenda:tubo"), {"estado": "En curso"})
        self.assertEqual(len(r.context["actividades"]), 20)
        self.assertContains(r, "estado=En+curso&amp;pagina=2")
        self.assertEqual(len(self.client.get(reverse("agenda:tubo"), {"estado": "En curso", "pagina": 3}).context["actividades"]), 5)

    def test_la_validacion_pagina_cola_e_historial_por_separado(self):
        ids = list(Actividad.objects.values_list("pk", flat=True)[:25])
        Evidencia.objects.bulk_create([Evidencia(actividad_id=pk, archivo="evidencias/x.png") for pk in ids])
        self.client.force_login(self.delegado)
        r = self.client.get(reverse("agenda:validacion"))
        self.assertEqual(r.context["cola"].paginator.count, 25)
        self.assertEqual(len(r.context["cola"]), 20)
        self.assertEqual(len(self.client.get(reverse("agenda:validacion"), {"cola": 2}).context["cola"]), 5)

    def test_ordenes_estables_para_paginar(self):
        # Una lista sin orden definido pagina de forma inconsistente: todas deben estar ordenadas.
        self.assertTrue(servicio.actividades_de_qs(self.func).ordered)
        self.assertTrue(servicio.tubo_qs().ordered)
        self.assertTrue(servicio.pendientes_de_validar(self.delegado).ordered)
        self.assertTrue(servicio.historial_de(self.delegado).ordered)

    def test_los_listados_de_indicadores_tambien_paginan(self):
        Item.objects.bulk_create([Item(nombre=f"Ítem {i:03d}", cargo=self.cargo, delegacion=self.sur) for i in range(45)])
        self.client.force_login(self.admin)
        r = self.client.get(reverse("indicadores:item-list"))
        self.assertEqual(len(r.context["items"]), 20)
        self.assertContains(r, "de 47 ítems")  # 45 + los 2 de la pauta de prueba
        self.assertEqual(len(self.client.get(reverse("indicadores:item-list"), {"page": 3}).context["items"]), 7)
