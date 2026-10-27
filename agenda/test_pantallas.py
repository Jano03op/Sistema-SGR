"""Pantallas de la agenda (diseño de Figma): perfil, registro y asignación, Mis actividades, El Tubo, tablero,
ponderaciones, validación, Coordinador y Administrador, sobre las operaciones de Actividades e Indicadores."""

from datetime import date
from unittest.mock import patch

from django.urls import reverse

from actividades.models import Actividad, Evidencia
from actividades.tests.base import HOY, BaseActividades, crear_usuario, imagen_png
from cuentas.validadores import Rol
from indicadores.models import Item, MetaItem

from .pantallas import servicios
from .models import Aviso, ConfirmacionMetas, DatosActividad


class PantallasBase(BaseActividades):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        # «Hoy» fijo (igual que la fecha de las actividades de prueba): la regla del tubo compara con hoy.
        parche = patch("agenda.pantallas.servicios.hoy", return_value=HOY)
        parche.start()
        cls.addClassCleanup(parche.stop)

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.companero = crear_usuario("companero@example.com", Rol.FUNCIONARIO, cls.delegacion, cls.cargo)
        cls.funcionario_b = crear_usuario("funcionario.b@example.com", Rol.FUNCIONARIO, cls.otra_delegacion, cls.cargo)
        cls.meta = MetaItem.objects.create(item=cls.item, periodo=cls.periodo, objetivo=4, peso=100)

    def entrar(self, usuario):
        self.client.force_login(usuario)

    def datos(self, **cambios):
        datos = {"fecha": "2026-10-15", "actividad": "Visita a un vecino (ficticio)", "accion": "Se orientó al vecino",
                 "contacto": "Vecino Demo", "fono": "+56912345678", "item": self.item.pk, "tubo": ""}
        datos.update(cambios)
        return datos

    def estado(self, actividad):
        return servicios.VistaActividad(Actividad.objects.select_related("item", "funcionario", "evidencia", "asignada_por").get(pk=actividad.pk)).estado


class RegistroYEvidenciaTests(PantallasBase):
    def test_el_funcionario_registra_sin_foto_y_queda_en_curso(self):
        self.entrar(self.funcionario)
        r = self.client.post(reverse("agenda:pantallas:actividad_nueva"), self.datos(fecha="2026-10-20", tubo="1"))
        self.assertRedirects(r, reverse("agenda:pantallas:actividades"), fetch_redirect_response=False)
        actividad = Actividad.objects.get(funcionario=self.funcionario)
        self.assertTrue(actividad.ingresa_agenda)  # es una tarea a futuro: puede ir al tubo
        self.assertFalse(Evidencia.objects.exists())
        self.assertEqual(self.estado(actividad), "En curso")
        pagina = self.client.get(reverse("agenda:pantallas:actividades"))
        self.assertContains(pagina, actividad.codigo)
        self.assertContains(pagina, "En curso")
        self.assertContains(pagina, reverse("actividades:historial_actividad", args=[actividad.pk]))

    def test_validaciones_del_formulario(self):
        self.entrar(self.funcionario)
        vacio = self.client.post(reverse("agenda:pantallas:actividad_nueva"), {"fecha": "", "actividad": "", "accion": "", "item": "abc"})
        self.assertEqual(vacio.status_code, 200)
        self.assertContains(vacio, "Campo obligatorio")
        telefono = self.client.post(reverse("agenda:pantallas:actividad_nueva"), self.datos(fono="abc"))
        self.assertContains(telefono, "teléfono válido")
        fuera = self.client.post(reverse("agenda:pantallas:actividad_nueva"), self.datos(fecha="2030-01-01"))
        self.assertContains(fuera, "período abierto")
        self.assertFalse(Actividad.objects.exists())

    def test_subir_evidencia_pasa_a_revision_y_bloquea(self):
        actividad = self.crear_actividad()
        self.entrar(self.funcionario)
        r = self.client.post(reverse("agenda:pantallas:actividad_evidencia", args=[actividad.pk]), {"archivo": imagen_png()})
        self.assertRedirects(r, reverse("agenda:pantallas:actividades"), fetch_redirect_response=False)
        self.assertEqual(self.estado(actividad), "En revisión")
        self.assertContains(self.client.get(reverse("agenda:pantallas:actividades")), "Solo lectura")
        # no se vuelve a subir ni se edita mientras está en revisión
        self.client.post(reverse("agenda:pantallas:actividad_evidencia", args=[actividad.pk]), {"archivo": imagen_png("otra.png")})
        self.assertEqual(Evidencia.objects.count(), 1)
        self.assertRedirects(self.client.get(reverse("agenda:pantallas:actividad_editar", args=[actividad.pk])),
                             reverse("agenda:pantallas:actividades"), fetch_redirect_response=False)

    def test_la_evidencia_debe_ser_una_imagen_real(self):
        from django.core.files.uploadedfile import SimpleUploadedFile

        actividad = self.crear_actividad()
        self.entrar(self.funcionario)
        for archivo in (SimpleUploadedFile("x.exe", b"x"), SimpleUploadedFile("falsa.png", b"no soy una imagen")):
            self.client.post(reverse("agenda:pantallas:actividad_evidencia", args=[actividad.pk]), {"archivo": archivo})
        self.assertFalse(Evidencia.objects.exists())

    def test_editar_solo_sin_evidencia_o_rechazada(self):
        actividad = self.crear_actividad()
        self.entrar(self.funcionario)
        r = self.client.post(reverse("agenda:pantallas:actividad_editar", args=[actividad.pk]), self.datos(actividad="Descripción nueva"))
        self.assertRedirects(r, reverse("agenda:pantallas:actividades"), fetch_redirect_response=False)
        self.assertEqual(Actividad.objects.get(pk=actividad.pk).descripcion, "Descripción nueva")
        self.entrar(self.companero)
        self.assertEqual(self.client.get(reverse("agenda:pantallas:actividad_editar", args=[actividad.pk])).status_code, 404)

    def test_alternar_tubo_solo_el_dueno(self):
        actividad = self.crear_actividad(ingresa_agenda=False, fecha=date(2026, 10, 20))
        self.entrar(self.companero)
        self.client.post(reverse("agenda:pantallas:actividad_tubo", args=[actividad.pk]))
        self.assertFalse(Actividad.objects.get(pk=actividad.pk).ingresa_agenda)
        self.entrar(self.funcionario)
        self.client.post(reverse("agenda:pantallas:actividad_tubo", args=[actividad.pk]))
        self.assertTrue(Actividad.objects.get(pk=actividad.pk).ingresa_agenda)


class ValidacionYAsignacionTests(PantallasBase):
    def test_el_delegado_aprueba_y_cuenta_para_el_tablero(self):
        actividad = self.crear_actividad()
        self.crear_evidencia(actividad)
        self.entrar(self.delegado)
        self.assertContains(self.client.get(reverse("agenda:pantallas:validacion")), actividad.codigo)
        self.client.post(reverse("agenda:pantallas:validar", args=[actividad.pk]), {"accion": "aprobar"})
        self.assertEqual(self.estado(actividad), "Finalizado")
        # Meta individual = objetivo 4 / 2 funcionarios activos = 2: una aprobada es 50% para uno y 0% para el otro
        tablero = self.client.get(reverse("agenda:pantallas:dashboard"))
        self.assertContains(tablero, "25%")
        self.assertContains(self.client.get(reverse("agenda:pantallas:validacion")), "Aprobada")

    def test_rechazo_exige_motivo_se_ve_y_se_corrige(self):
        actividad = self.crear_actividad()
        self.crear_evidencia(actividad)
        self.entrar(self.delegado)
        self.client.post(reverse("agenda:pantallas:validar", args=[actividad.pk]), {"accion": "rechazar", "motivo": ""})
        self.assertEqual(self.estado(actividad), "En revisión")
        self.client.post(reverse("agenda:pantallas:validar", args=[actividad.pk]), {"accion": "rechazar", "motivo": "Foto borrosa"})
        self.assertEqual(self.estado(actividad), "En curso")
        self.entrar(self.funcionario)
        self.assertContains(self.client.get(reverse("agenda:pantallas:actividades")), "Rechazada: Foto borrosa")
        self.client.post(reverse("agenda:pantallas:actividad_evidencia", args=[actividad.pk]), {"archivo": imagen_png("nueva.png")})
        self.assertEqual(self.estado(actividad), "En revisión")

    def test_solo_el_delegado_de_la_delegacion_valida(self):
        actividad = self.crear_actividad()
        self.crear_evidencia(actividad)
        self.entrar(self.delegado_ajeno)
        self.assertEqual(self.client.post(reverse("agenda:pantallas:validar", args=[actividad.pk]), {"accion": "aprobar"}).status_code, 404)
        self.entrar(self.funcionario)
        self.assertEqual(self.client.post(reverse("agenda:pantallas:validar", args=[actividad.pk]), {"accion": "aprobar"}).status_code, 403)
        self.assertEqual(self.estado(actividad), "En revisión")

    def test_el_delegado_asigna_y_el_funcionario_la_ve_por_hacer(self):
        self.entrar(self.delegado)
        pantalla = self.client.get(reverse("agenda:pantallas:actividad_nueva"))
        self.assertContains(pantalla, "Asignar actividad")
        r = self.client.post(reverse("agenda:pantallas:actividad_nueva"), self.datos(cargo=self.cargo.pk, funcionario=self.funcionario.pk))
        self.assertRedirects(r, reverse("agenda:pantallas:actividades"), fetch_redirect_response=False)
        actividad = Actividad.objects.get()
        self.assertEqual((actividad.funcionario, actividad.asignada_por), (self.funcionario, self.delegado))
        self.assertEqual(self.estado(actividad), "Por hacer")
        self.assertContains(self.client.get(reverse("agenda:pantallas:actividades")), actividad.codigo)  # «Actividades asignadas»
        self.entrar(self.funcionario)
        self.assertContains(self.client.get(reverse("agenda:pantallas:actividades")), "Por hacer")
        self.client.post(reverse("agenda:pantallas:actividad_evidencia", args=[actividad.pk]), {"archivo": imagen_png()})
        self.assertEqual(self.estado(actividad), "En revisión")

    def test_no_se_asigna_fuera_de_la_delegacion(self):
        self.entrar(self.delegado)
        r = self.client.post(reverse("agenda:pantallas:actividad_nueva"), self.datos(cargo=self.cargo.pk, funcionario=self.funcionario_b.pk))
        self.assertEqual(r.status_code, 200)
        self.assertFalse(Actividad.objects.exists())


class TuboYFotosTests(PantallasBase):
    def setUp(self):
        self.propia = self.crear_actividad(descripcion="DescripcionPropia", ingresa_agenda=True)
        self.de_companero = self.crear_actividad(funcionario=self.companero, descripcion="DescripcionColega", ingresa_agenda=True)
        self.ajena = self.crear_actividad(funcionario=self.funcionario_b, item=self.item_otra_delegacion,
                                          descripcion="DescripcionAjena", ingresa_agenda=True)
        self.sin_marca = self.crear_actividad(descripcion="NoMarcada")

    def test_el_tubo_muestra_las_tareas_marcadas_de_todos(self):
        self.entrar(self.funcionario)
        r = self.client.get(reverse("agenda:pantallas:tubo"))
        for texto in ("DescripcionPropia", "DescripcionColega", "DescripcionAjena"):
            self.assertContains(r, texto)
        self.assertNotContains(r, "NoMarcada")
        self.entrar(self.delegado)
        self.assertContains(self.client.get(reverse("agenda:pantallas:tubo")), "DescripcionAjena")

    def test_filtros_y_valores_invalidos(self):
        self.entrar(self.funcionario)
        r = self.client.get(reverse("agenda:pantallas:tubo"), {"funcionario": self.companero.pk})
        self.assertContains(r, "DescripcionColega")
        self.assertNotContains(r, "DescripcionAjena")
        self.assertEqual(self.client.get(reverse("agenda:pantallas:tubo"), {"estado": "inventado"}).status_code, 400)
        self.assertEqual(self.client.get(reverse("agenda:pantallas:tubo"), {"funcionario": "abc"}).status_code, 400)

    def test_coordinador_y_administrador_tambien_ven_el_tubo(self):
        for usuario in (self.coordinador, self.administrador):
            self.entrar(usuario)
            r = self.client.get(reverse("agenda:pantallas:tubo"))
            self.assertEqual(r.status_code, 200)
            self.assertContains(r, "DescripcionAjena")

    def test_fotos(self):
        self.crear_evidencia(self.propia)
        self.crear_evidencia(self.sin_marca)
        url_propia = reverse("agenda:pantallas:evidencia", args=[self.propia.pk])
        url_sin_marca = reverse("agenda:pantallas:evidencia", args=[self.sin_marca.pk])
        for usuario, esperado in ((self.funcionario, 200), (self.companero, 200), (self.delegado, 200),
                                  (self.funcionario_b, 200)):  # propia está en el tubo
            self.entrar(usuario)
            respuesta = self.client.get(url_propia)
            self.assertEqual(respuesta.status_code, esperado)
            respuesta.close()
        self.entrar(self.companero)
        self.assertEqual(self.client.get(url_sin_marca).status_code, 404)  # fuera del tubo: solo dueño y su Delegado
        self.entrar(self.delegado_ajeno)
        self.assertEqual(self.client.get(url_sin_marca).status_code, 404)
        for usuario in (self.coordinador, self.administrador):  # ven todas las fotos, como antes
            self.entrar(usuario)
            respuesta = self.client.get(url_sin_marca)
            self.assertEqual(respuesta.status_code, 200)
            respuesta.close()


class TableroYPonderacionesTests(PantallasBase):
    def test_tablero_por_cargo_sin_los_accesos_de_asignar_validar_ni_pautas(self):
        self.entrar(self.delegado)
        r = self.client.get(reverse("agenda:pantallas:dashboard"))
        self.assertContains(r, self.cargo.nombre)
        self.assertContains(r, self.funcionario.get_full_name())
        self.assertContains(r, reverse("agenda:pantallas:funcionario_detalle", args=[self.funcionario.pk]))
        for ruta in (reverse("actividades:asignar"), reverse("indicadores:pautas"), reverse("actividades:cola_validacion")):
            self.assertNotContains(r, ruta)  # ni botones de asignar, validar o pautas dentro del tablero

    def test_detalle_del_funcionario_solo_de_su_delegacion(self):
        self.entrar(self.delegado)
        self.assertEqual(self.client.get(reverse("agenda:pantallas:funcionario_detalle", args=[self.funcionario.pk])).status_code, 200)
        for pk in (self.funcionario_b.pk, self.delegado.pk, 999999):
            self.assertEqual(self.client.get(reverse("agenda:pantallas:funcionario_detalle", args=[pk])).status_code, 404)

    def test_ponderaciones_guarda_items_y_pesos(self):
        self.entrar(self.delegado)
        r = self.client.post(reverse("agenda:pantallas:ponderaciones"), {
            "cargo": self.cargo.pk, "nombre": ["Visitas a terreno", "Ítem nuevo"], "ponderador": ["70", "30"], "meta": ["12", "6"]})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(MetaItem.objects.get(item=self.item, periodo=self.periodo).peso, 70)
        self.assertTrue(Item.objects.filter(nombre="Ítem nuevo", delegacion=self.delegacion, cargo=self.cargo, activo=True).exists())
        invalida = self.client.post(reverse("agenda:pantallas:ponderaciones"), {
            "cargo": self.cargo.pk, "nombre": ["Visitas a terreno"], "ponderador": ["70"], "meta": ["12"]})
        self.assertContains(invalida, "deben sumar 100")

    def test_ponderaciones_solo_para_el_delegado(self):
        for usuario in (self.funcionario, self.coordinador, self.administrador):
            self.entrar(usuario)
            self.assertEqual(self.client.get(reverse("agenda:pantallas:ponderaciones")).status_code, 403)


class MenusYPantallasDelEquipoTests(PantallasBase):
    def test_los_menus_ya_no_enlazan_buscar_por_codigo(self):
        buscar = reverse("actividades:buscar_codigo")
        for usuario in (self.funcionario, self.delegado):
            self.entrar(usuario)
            self.assertNotContains(self.client.get(reverse("agenda:pantallas:inicio"), follow=True), buscar)

    def test_las_pantallas_de_actividades_del_equipo_siguen_disponibles(self):
        self.entrar(self.funcionario)
        self.assertEqual(self.client.get(reverse("actividades:mis_actividades")).status_code, 200)
        self.entrar(self.delegado)
        for nombre in ("cola_validacion", "historial_validaciones", "asignar"):
            self.assertEqual(self.client.get(reverse(f"actividades:{nombre}")).status_code, 200)

    def test_las_consultas_de_solo_lectura_del_equipo_siguen_disponibles(self):
        self.entrar(self.delegado)
        self.assertEqual(self.client.get("/agenda/delegado/").status_code, 200)
        self.assertEqual(self.client.get("/agenda/tubo/").status_code, 200)


class PerfilCompromisoYAvisosTests(PantallasBase):
    def test_perfil_muestra_metas_y_confirma_el_compromiso(self):
        self.entrar(self.funcionario)
        r = self.client.get(reverse("agenda:pantallas:perfil"))
        self.assertContains(r, "Mis metas trimestrales")
        self.assertContains(r, self.item.nombre)
        self.assertContains(r, "Confirmar compromiso")
        self.client.post(reverse("agenda:pantallas:compromiso"))
        self.assertTrue(ConfirmacionMetas.objects.filter(funcionario=self.funcionario, periodo=self.periodo).exists())
        self.assertContains(self.client.get(reverse("agenda:pantallas:perfil")), "Compromiso confirmado")
        # si el Delegado cambia la pauta, vuelve a pedir la confirmación
        MetaItem.objects.filter(pk=self.meta.pk).update(objetivo=9)
        self.assertContains(self.client.get(reverse("agenda:pantallas:perfil")), "Vuelve a confirmar")

    def test_el_perfil_solo_es_del_funcionario(self):
        for usuario in (self.delegado, self.coordinador, self.administrador):
            self.entrar(usuario)
            self.assertEqual(self.client.get(reverse("agenda:pantallas:perfil")).status_code, 403)

    def test_los_avisos_siguen_a_lo_que_ocurre_en_actividades(self):
        actividad = self.crear_actividad()
        self.crear_evidencia(actividad)
        self.assertTrue(Aviso.objects.filter(destinatario=self.delegado, actividad=actividad).exists())  # a validar
        self.entrar(self.delegado)
        self.client.post(reverse("agenda:pantallas:validar", args=[actividad.pk]), {"accion": "aprobar"})
        aviso = Aviso.objects.get(destinatario=self.funcionario, mensaje__contains="aprobada")
        self.entrar(self.funcionario)
        self.assertContains(self.client.get(reverse("agenda:pantallas:perfil")), "fue aprobada")
        self.assertEqual(self.client.post(reverse("agenda:pantallas:aviso_leer", args=[aviso.pk])).status_code, 200)
        self.assertTrue(Aviso.objects.get(pk=aviso.pk).leido)
        otro = Aviso.objects.filter(destinatario=self.delegado).first()
        self.client.post(reverse("agenda:pantallas:aviso_leer", args=[otro.pk]))  # el de otro usuario no se toca
        self.assertFalse(Aviso.objects.get(pk=otro.pk).leido)

    def test_asignar_avisa_al_funcionario(self):
        self.entrar(self.delegado)
        self.client.post(reverse("agenda:pantallas:actividad_nueva"), self.datos(cargo=self.cargo.pk, funcionario=self.funcionario.pk))
        self.assertTrue(Aviso.objects.filter(destinatario=self.funcionario, mensaje__contains="asignó").exists())


class DesactivarYNotaTests(PantallasBase):
    def test_desactivar_oculta_la_actividad(self):
        actividad = self.crear_actividad(descripcion="Para desactivar")
        self.entrar(self.funcionario)
        self.client.post(reverse("agenda:pantallas:actividad_desactivar", args=[actividad.pk]))
        self.assertTrue(DatosActividad.objects.get(actividad=actividad).desactivada)
        self.assertNotContains(self.client.get(reverse("agenda:pantallas:actividades")), actividad.codigo)

    def test_no_se_desactiva_en_revision_ni_la_de_otro(self):
        enviada = self.crear_actividad()
        self.crear_evidencia(enviada)
        ajena = self.crear_actividad(funcionario=self.companero)
        self.entrar(self.funcionario)
        self.client.post(reverse("agenda:pantallas:actividad_desactivar", args=[enviada.pk]))
        self.client.post(reverse("agenda:pantallas:actividad_desactivar", args=[ajena.pk]))
        self.assertFalse(DatosActividad.objects.filter(desactivada=True).exists())

    def test_la_nota_del_funcionario_llega_a_la_validacion(self):
        actividad = self.crear_actividad()
        self.entrar(self.funcionario)
        self.client.post(reverse("agenda:pantallas:actividad_evidencia", args=[actividad.pk]),
                         {"archivo": imagen_png(), "observacion": "Foto tomada en la plaza"})
        self.entrar(self.delegado)
        self.assertContains(self.client.get(reverse("agenda:pantallas:validacion")), "Foto tomada en la plaza")


class CoordinadorYAdministradorTests(PantallasBase):
    def test_delegaciones_con_porcentaje_y_detalle_con_funcionarios(self):
        actividad = self.crear_actividad()
        self.crear_evidencia(actividad).aprobar(self.delegado)
        for usuario in (self.coordinador, self.administrador):
            self.entrar(usuario)
            lista = self.client.get(reverse("agenda:pantallas:delegaciones"))
            self.assertContains(lista, self.delegacion.nombre)
            self.assertContains(lista, reverse("agenda:pantallas:delegacion_detalle", args=[self.delegacion.pk]))
            detalle = self.client.get(reverse("agenda:pantallas:delegacion_detalle", args=[self.delegacion.pk]))
            self.assertContains(detalle, self.cargo.nombre)
            self.assertContains(detalle, self.funcionario.get_full_name())   # funcionarios con su porcentaje
            self.assertContains(detalle, self.companero.get_full_name())
            self.assertContains(detalle, "50%")                               # una aprobada de meta individual 2
            self.assertNotContains(detalle, self.funcionario_b.get_full_name())

    def test_detalle_de_funcionario_para_coordinador_y_admin(self):
        for usuario in (self.coordinador, self.administrador):
            self.entrar(usuario)
            self.assertEqual(self.client.get(reverse("agenda:pantallas:funcionario_detalle", args=[self.funcionario_b.pk])).status_code, 200)

    def test_roles_sin_permiso(self):
        for usuario in (self.funcionario, self.delegado):
            self.entrar(usuario)
            self.assertEqual(self.client.get(reverse("agenda:pantallas:delegaciones")).status_code, 403)
            self.assertEqual(self.client.get(reverse("agenda:pantallas:panel_admin")).status_code, 403)

    def test_panel_del_administrador_enlaza_los_mantenedores(self):
        self.entrar(self.administrador)
        r = self.client.get(reverse("agenda:pantallas:panel_admin"))
        for nombre in ("cuentas:usuarios_list", "organizacion:delegacion_list", "organizacion:cargo_list", "indicadores:periodos",
                       "indicadores:items", "indicadores:metas"):
            self.assertContains(r, reverse(nombre))

    def test_inicio_redirige_por_rol(self):
        for usuario, destino in ((self.funcionario, "agenda:pantallas:perfil"), (self.delegado, "agenda:pantallas:dashboard"),
                                 (self.coordinador, "agenda:pantallas:delegaciones"), (self.administrador, "agenda:pantallas:panel_admin")):
            self.entrar(usuario)
            self.assertRedirects(self.client.get(reverse("agenda:pantallas:inicio")), reverse(destino), fetch_redirect_response=False)


class CabeceraYAccesosDelDelegadoTests(PantallasBase):
    def test_mis_actividades_ofrece_la_accion_segun_el_rol(self):
        self.entrar(self.delegado)
        self.assertContains(self.client.get(reverse("agenda:pantallas:actividades")), "+ Asignar actividad")
        self.entrar(self.funcionario)
        self.assertContains(self.client.get(reverse("agenda:pantallas:actividades")), "+ Nueva actividad")

    def test_la_campana_esta_en_el_menu_con_el_numero_de_avisos(self):
        actividad = self.crear_actividad()
        self.crear_evidencia(actividad)  # avisa al Delegado
        self.entrar(self.delegado)
        for ruta in (reverse("agenda:pantallas:dashboard"), reverse("cuentas:inicio")):
            r = self.client.get(ruta)
            self.assertContains(r, "data-campana")
            self.assertContains(r, "subió evidencia")
            self.assertContains(r, 'data-campana-cnt>1<')

    def test_el_dashboard_dice_delegado_y_su_delegacion(self):
        self.entrar(self.delegado)
        self.assertContains(self.client.get(reverse("agenda:pantallas:dashboard")), f"Delegado {self.delegacion.nombre} · Período trimestral actual")


class TableroPorCargoTests(PantallasBase):
    def test_tarjeta_del_cargo_y_funcionarios_con_su_rendimiento_y_detalle(self):
        actividad = self.crear_actividad()
        self.crear_evidencia(actividad).aprobar(self.delegado)
        self.entrar(self.delegado)
        r = self.client.get(reverse("agenda:pantallas:dashboard"), {"cargo": self.cargo.pk})
        self.assertContains(r, "cumplimiento")                      # medidor del cargo
        self.assertContains(r, "25%")                                # promedio de 50% y 0%
        self.assertContains(r, "Funcionarios")
        self.assertContains(r, "Ver detalle")
        self.assertContains(r, reverse("agenda:pantallas:funcionario_detalle", args=[self.funcionario.pk]))
        detalle = self.client.get(reverse("agenda:pantallas:funcionario_detalle", args=[self.funcionario.pk]))
        self.assertContains(detalle, "Cumplimiento ponderado")
        for columna in ("Ponderador", "Meta trimestre", "Avance actual", "% Cumplimiento"):
            self.assertContains(detalle, columna)
        self.assertContains(detalle, self.item.nombre)
        self.assertContains(detalle, "50%")


class TuboSoloConTareasAFuturoTests(PantallasBase):
    """El tubo es para tareas a futuro (requieren tiempo o contactar a más personas), no para lo que se hace hoy."""

    FUTURA, PASADA = "2026-10-20", "2026-10-10"

    def registrar(self, usuario=None, **cambios):
        self.entrar(usuario or self.funcionario)
        return self.client.post(reverse("agenda:pantallas:actividad_nueva"), self.datos(**cambios))

    def test_una_tarea_de_hoy_no_puede_ir_al_tubo(self):
        for fecha in ("2026-10-15", self.PASADA):  # hoy y una fecha pasada
            with self.subTest(fecha=fecha):
                r = self.registrar(fecha=fecha, tubo="1")
                self.assertEqual(r.status_code, 200)  # vuelve al formulario con el mensaje
                self.assertContains(r, "Solo las tareas a futuro pueden ir al tubo")
                self.assertFalse(Actividad.objects.exists())

    def test_una_tarea_a_futuro_si_puede_ir_al_tubo(self):
        r = self.registrar(fecha=self.FUTURA, tubo="1")
        self.assertRedirects(r, reverse("agenda:pantallas:actividades"), fetch_redirect_response=False)
        self.assertTrue(Actividad.objects.get().ingresa_agenda)

    def test_una_tarea_de_hoy_sin_tubo_se_registra_normal(self):
        r = self.registrar(fecha="2026-10-15", tubo="")
        self.assertRedirects(r, reverse("agenda:pantallas:actividades"), fetch_redirect_response=False)
        self.assertFalse(Actividad.objects.get().ingresa_agenda)

    def test_el_delegado_tampoco_asigna_al_tubo_una_tarea_de_hoy(self):
        r = self.registrar(self.delegado, cargo=self.cargo.pk, funcionario=self.funcionario.pk, fecha="2026-10-15", tubo="1")
        self.assertEqual(r.status_code, 200)
        self.assertFalse(Actividad.objects.exists())
        r = self.registrar(self.delegado, cargo=self.cargo.pk, funcionario=self.funcionario.pk, fecha=self.FUTURA, tubo="1")
        self.assertRedirects(r, reverse("agenda:pantallas:actividades"), fetch_redirect_response=False)
        self.assertTrue(Actividad.objects.get().ingresa_agenda)

    def test_editar_no_permite_mover_al_tubo_una_tarea_de_hoy(self):
        actividad = self.crear_actividad(fecha=date(2026, 10, 20), ingresa_agenda=True)
        self.entrar(self.funcionario)
        r = self.client.post(reverse("agenda:pantallas:actividad_editar", args=[actividad.pk]),
                             self.datos(fecha="2026-10-15", tubo="1"))
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "Solo las tareas a futuro pueden ir al tubo")
        self.assertEqual(Actividad.objects.get(pk=actividad.pk).fecha, date(2026, 10, 20))
        # sacarla del tubo y adelantarla a hoy sí se puede
        r = self.client.post(reverse("agenda:pantallas:actividad_editar", args=[actividad.pk]),
                             self.datos(fecha="2026-10-15", tubo=""))
        self.assertRedirects(r, reverse("agenda:pantallas:actividades"), fetch_redirect_response=False)
        self.assertFalse(Actividad.objects.get(pk=actividad.pk).ingresa_agenda)

    def test_una_tarea_ya_en_el_tubo_conserva_su_marca_si_la_fecha_no_cambia(self):
        actividad = self.crear_actividad(fecha=date(2026, 10, 10), ingresa_agenda=True)  # marcada cuando era futura
        self.entrar(self.funcionario)
        r = self.client.post(reverse("agenda:pantallas:actividad_editar", args=[actividad.pk]),
                             self.datos(fecha=self.PASADA, tubo="1", actividad="Descripción ajustada"))
        self.assertRedirects(r, reverse("agenda:pantallas:actividades"), fetch_redirect_response=False)
        self.assertTrue(Actividad.objects.get(pk=actividad.pk).ingresa_agenda)

    def test_el_interruptor_de_mis_actividades_respeta_la_regla(self):
        de_hoy = self.crear_actividad(descripcion="De hoy")
        futura = self.crear_actividad(descripcion="Futura", fecha=date(2026, 10, 20))
        self.entrar(self.funcionario)
        self.client.post(reverse("agenda:pantallas:actividad_tubo", args=[de_hoy.pk]))
        self.assertFalse(Actividad.objects.get(pk=de_hoy.pk).ingresa_agenda)  # no sube
        self.client.post(reverse("agenda:pantallas:actividad_tubo", args=[futura.pk]))
        self.assertTrue(Actividad.objects.get(pk=futura.pk).ingresa_agenda)   # sube
        self.client.post(reverse("agenda:pantallas:actividad_tubo", args=[futura.pk]))
        self.assertFalse(Actividad.objects.get(pk=futura.pk).ingresa_agenda)  # retirar siempre se puede

    def test_retirar_del_tubo_una_tarea_cuya_fecha_ya_llego_si_se_puede(self):
        marcada = self.crear_actividad(fecha=date(2026, 10, 10), ingresa_agenda=True)
        self.entrar(self.funcionario)
        self.client.post(reverse("agenda:pantallas:actividad_tubo", args=[marcada.pk]))
        self.assertFalse(Actividad.objects.get(pk=marcada.pk).ingresa_agenda)

    def test_las_pantallas_explican_la_regla_y_bloquean_el_interruptor(self):
        self.crear_actividad(descripcion="De hoy")
        self.entrar(self.funcionario)
        formulario = self.client.get(reverse("agenda:pantallas:actividad_nueva"))
        self.assertContains(formulario, 'data-hoy="2026-10-15"')
        self.assertContains(formulario, "Solo para tareas a futuro")
        lista = self.client.get(reverse("agenda:pantallas:actividades"))
        self.assertContains(lista, 'title="Solo las tareas a futuro pueden ir al tubo"')
        self.assertContains(self.client.get(reverse("agenda:pantallas:tubo")), "tareas a futuro")
