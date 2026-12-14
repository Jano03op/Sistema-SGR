from pathlib import Path
from unittest.mock import patch

from django.test import override_settings
from django.urls import reverse

from cuentas.validadores import Rol
from indicadores.models import Item

from actividades.tests.base import CLAVE, HOY, BaseActividades, crear_usuario


@override_settings(PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"])
class AsignarUnificadoTests(BaseActividades):
    def setUp(self):
        super().setUp()
        self.client.force_login(self.delegado)

    def test_pantalla_asignar_muestra_navegacion_unificada_y_pestana_periodo_activa(self):
        respuesta = self.client.get(reverse("actividades:asignar"))
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "Actividad del período")
        self.assertContains(respuesta, "Compromiso / El Tubo")
        self.assertContains(respuesta, 'class="ui-segmented-tab is-active" aria-current="page"')
        self.assertContains(respuesta, 'class="ui-panel ui-panel--form"')
        self.assertContains(respuesta, 'class="asignacion-grilla"')
        self.assertContains(respuesta, reverse("actividades:asignar"))
        # T1: la pestaña de entrada separada apunta a Nuevo compromiso.
        self.assertContains(respuesta, reverse("actividades:compromiso_nuevo"))

    def test_pantalla_solicitud_nueva_muestra_navegacion_unificada_y_pestana_solicitud_activa(self):
        respuesta = self.client.get(reverse("actividades:solicitud_nueva"))
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "Actividad del período")
        self.assertContains(respuesta, "Compromiso / El Tubo")
        self.assertContains(respuesta, 'class="ui-segmented-tab is-active" aria-current="page"')
        self.assertContains(respuesta, 'class="ui-panel ui-panel--form"')
        self.assertContains(respuesta, 'class="ui-form-grid"')
        self.assertContains(respuesta, reverse("actividades:asignar"))
        # La pantalla legada conserva su enlace y también ofrece la entrada separada.
        self.assertContains(respuesta, reverse("actividades:compromiso_nuevo"))

    def test_compromiso_nuevo_del_delegado_permite_cambiar_de_formulario(self):
        respuesta = self.client.get(reverse("actividades:compromiso_nuevo"))
        self.assertEqual(respuesta.status_code, 200)
        destino = reverse("actividades:compromiso_nuevo")
        self.assertContains(respuesta, f'href="{reverse("actividades:asignar")}" class="ui-segmented-tab"')
        self.assertContains(respuesta, f'href="{destino}" class="ui-segmented-tab is-active" aria-current="page"')
        self.assertContains(respuesta, 'name="funcionario"')

    def test_menu_lateral_mantiene_asignar_activo_en_ambas_pantallas(self):
        for ruta in ("actividades:asignar", "actividades:solicitud_nueva"):
            with self.subTest(ruta=ruta):
                r = self.client.get(reverse(ruta))
                self.assertContains(r, f'href="{reverse("actividades:asignar")}" class="sidebar-item" title="Asignar actividad" aria-current="page"')

    # ------------------------------------------------------------------
    # T1 (S1-S6): presentación común centrada para la pestaña de período.
    # ------------------------------------------------------------------

    def test_conserva_validacion_nativa_de_cada_modo(self):
        periodo = self._contenido('actividades:asignar')
        compromiso = self._contenido('actividades:compromiso_nuevo')
        self.assertIn('<form method="post" novalidate>', periodo)
        self.assertIn('<form method="post">', compromiso)

    def _contenido(self, ruta):
        respuesta = self.client.get(reverse(ruta))
        self.assertEqual(respuesta.status_code, 200)
        return respuesta.content.decode()

    def test_asignar_encabezado_con_cupo_neutral_antes_de_las_pestanas(self):
        """S1: H1 común y píldora de cupo en el encabezado, arriba de las pestañas.

        Sin funcionario elegido la salida de cupo es neutra y veraz: la ruta
        GET de ``asignar`` no consulta un saldo que aún no tiene dueño.
        """
        contenido = self._contenido("actividades:asignar")
        self.assertIn("<h1>Asignar actividad</h1>", contenido)
        self.assertIn("data-asignacion-cupo", contenido)
        self.assertIn("data-asignacion-cupo-valor", contenido)
        self.assertIn("Cupo diario", contenido)
        self.assertIn("Seleccione un funcionario para consultar su cupo.", contenido)
        self.assertIn("Límite diario compartido entre actividades y compromisos", contenido)
        # La ruta de período no lleva cupo real (T2): ningún saldo supuesto.
        self.assertNotIn(" de 7 disponibles", contenido)
        # El encabezado completo aparece antes de las pestañas segmentadas.
        self.assertLess(contenido.index("<h1>Asignar actividad</h1>"),
                        contenido.index("ui-segmented-tabs"))

    def test_asignar_presentacion_unificada_centrada(self):
        """S2/S3/S4: contenedor centrado, filas 3/2/1, labels limpios."""
        contenido = self._contenido("actividades:asignar")
        self.assertIn('class="asignacion-contenido"', contenido)
        self.assertIn('class="asignacion-grilla"', contenido)
        self.assertIn('class="asignacion-fila asignacion-fila--3"', contenido)
        self.assertIn('class="asignacion-fila asignacion-fila--2"', contenido)
        self.assertIn('class="ui-panel ui-panel--form"', contenido)
        # S3: tildes corregidas sin tocar Python; asterisco solo en requeridos.
        self.assertIn("Ítem *</label>", contenido)
        self.assertIn(">Acción</label>", contenido)
        self.assertIn("Descripción *</label>", contenido)
        # S2: sin insignias repetitivas de requisito bajo cada etiqueta.
        self.assertNotIn("ingreso-requisito", contenido)
        # S3: la sección comunal reemplaza el <fieldset> de borde nativo.
        self.assertNotIn("<fieldset>", contenido)
        self.assertIn("Vínculo comunal", contenido)
        # S4: ícono de la organización alineado dentro del input público.
        self.assertIn('class="vinculo-organizacion"', contenido)
        self.assertIn("vinculo-organizacion-icono", contenido)
        # Solo el título de sección conserva «(opcional)».
        self.assertIn("Vínculo comunal <span class=\"asignacion-opcional\">(opcional)</span>", contenido)
        self.assertIn('<label for="vinculo-organizacion">Organización comunal</label>', contenido)
        self.assertNotIn("Organización comunal (opcional)", contenido)

    def test_estilos_de_ancho_compartido_y_colapso_movil(self):
        css = Path('actividades/static/actividades/asignacion-ui.css').read_text(encoding='utf-8')
        self.assertIn('.asignacion-contenido { width: 100%; max-width: 56rem;', css)
        self.assertIn('.asignacion-nav { width: 100%; max-width: 56rem;', css)
        self.assertIn('@media (max-width: 899px)', css)
        self.assertIn('.asignacion-fila--2, .asignacion-fila--3 { grid-template-columns: minmax(0, 1fr); }', css)

    def test_titulo_y_pestana_cambian_segun_el_modo(self):
        periodo = self._contenido("actividades:asignar")
        compromiso = self._contenido("actividades:compromiso_nuevo")
        self.assertIn("<h1>Asignar actividad</h1>", periodo)
        self.assertIn("<h1>Ingresar compromiso</h1>", compromiso)
        self.assertIn("Compromiso / El Tubo", periodo)
        self.assertNotIn("Solicitud territorial / El Tubo", periodo)
        self.assertIn('class="ui-segmented-tabs asignacion-nav"', periodo)
        self.assertLess(periodo.index("<h1>Asignar actividad</h1>"),
                        periodo.index("ui-segmented-tabs"))

    def test_actividad_incluye_contacto_y_accion_corta_con_placeholders(self):
        contenido = self._contenido("actividades:asignar")
        self.assertIn('name="contacto"', contenido)
        self.assertIn('name="telefono"', contenido)
        self.assertIn('for="id_contacto">Persona de contacto</label>', contenido)
        self.assertIn('for="id_telefono">Teléfono</label>', contenido)
        self.assertIn('<input type="text" name="accion"', contenido)
        self.assertIn('placeholder="Ej: Visita en terreno, entrega de oficio, coordinación vecinal..."', contenido)
        self.assertIn('placeholder="Detalla el trabajo a realizar y consideraciones para la evidencia..."', contenido)

    def test_asignar_guarda_contacto_telefono_y_accion(self):
        with patch('django.utils.timezone.localdate', return_value=HOY):
            respuesta = self.client.post(reverse("actividades:asignar"), {
                "funcionario": self.funcionario.pk, "item": self.item.pk,
                "fecha": HOY.isoformat(), "contacto": "Vecina Demo",
                "telefono": "912345678", "accion": "Visita en terreno",
                "descripcion": "Atención de prueba",
            })
        self.assertEqual(respuesta.status_code, 302)
        from actividades.models import Actividad
        actividad = Actividad.objects.get(descripcion="Atención de prueba")
        self.assertEqual((actividad.contacto, actividad.telefono, actividad.accion),
                         ("Vecina Demo", "912345678", "Visita en terreno"))

    def test_datos_adicionales_cerrados_por_defecto_y_abiertos_con_errores(self):
        contenido = self._contenido("actividades:compromiso_nuevo")
        self.assertIn('<details class="asignacion-datos">', contenido)
        self.assertIn("Datos adicionales (opcionales)", contenido)
        respuesta = self.client.post(reverse("actividades:compromiso_nuevo"), {
            "funcionario": self.funcionario.pk, "item": "",
            "fecha_limite": HOY.isoformat(), "contacto": "Vecina Demo",
            "descripcion": "Compromiso con error", "area_persona": "Barrio Norte",
        })
        rerender = respuesta.content.decode()
        self.assertIn('<details class="asignacion-datos" open>', rerender)
        self.assertIn('value="Barrio Norte"', rerender)
        self.assertIn('class="asignacion-fila asignacion-fila--2"', rerender)

    def test_compromiso_usa_cancelar_y_mantiene_su_destino(self):
        contenido = self._contenido("actividades:compromiso_nuevo")
        self.assertIn(f'<a class="ui-button ui-button--text" href="{reverse("agenda:tubo")}">Cancelar</a>', contenido)
        self.assertNotIn("Volver a El Tubo", contenido)

    def test_asignar_orden_de_botones_secundario_izquierda_primario_derecha(self):
        """S2: Cancelar a la izquierda y Asignar actividad (primario) a la derecha."""
        contenido = self._contenido("actividades:asignar")
        self.assertIn('>Cancelar</a>', contenido)
        self.assertIn('class="ui-button ui-button--primary" type="submit">Asignar actividad</button>', contenido)
        self.assertLess(contenido.index(">Cancelar</a>"),
                        contenido.index(">Asignar actividad</button>"))

    def test_asignar_post_invalido_conserva_errores_valores_y_marca(self):
        """S6: el re-render conserva CSRF, errores por campo y valores elegidos."""
        respuesta = self.client.post(reverse("actividades:asignar"), {
            "item": self.item.pk, "fecha": HOY.isoformat(),
            "descripcion": "Atención de prueba", "accion": ""})
        self.assertEqual(respuesta.status_code, 200)
        contenido = respuesta.content.decode()
        self.assertIn("csrfmiddlewaretoken", contenido)
        self.assertIn("Este campo es obligatorio.", contenido)  # funcionario vacío
        self.assertIn('<option value="%d" selected' % self.item.pk, contenido)
        # El encabezado con cupo neutro sigue presente tras el error.
        self.assertIn("Seleccione un funcionario para consultar su cupo.", contenido)

    def test_pantallas_legada_y_propia_conservan_su_interfaz(self):
        """PRESERVE: personal y rutas legadas no migran a la presentación común."""
        contenido = self._contenido("actividades:solicitud_nueva")
        self.assertIn("ui-panel ui-panel--form", contenido)
        self.assertIn("ui-segmented-tabs", contenido)
        self.assertNotIn("Detalla el trabajo a realizar", contenido)
        self.assertNotIn("data-asignacion-cupo", contenido)
        self.assertNotIn("vinculo-organizacion-icono", contenido)
        self.client.force_login(self.funcionario)
        propio = self._contenido("actividades:compromiso_nuevo")
        self.assertIn("ingreso-titulo", propio)
        self.assertNotIn("data-asignacion-cupo", propio)
        self.assertNotIn("Detalla el trabajo a realizar", propio)

    # ------------------------------------------------------------------
    # T2 (S1/S5-S6): cupo real del destinatario y option vacío localizado.
    # ------------------------------------------------------------------

    def _crear_solicitudes_hoy(self, cantidad):
        from actividades.solicitudes import Solicitud

        for indice in range(cantidad):
            Solicitud.objects.create(
                funcionario=self.funcionario, item=self.item,
                descripcion="Compromiso (dato ficticio)", contacto="Vecino Demo",
                fecha_limite=HOY, creador=self.delegado)

    def test_get_asignar_con_funcionario_cupo_precarga_destinatario_y_cupo_real(self):
        """S1: el GET autorizado muestra la persona elegida y SU cupo real."""
        self._crear_solicitudes_hoy(2)
        respuesta = self.client.get(reverse("actividades:asignar"),
                                    {"funcionario_cupo": self.funcionario.pk})
        self.assertEqual(respuesta.status_code, 200)
        contenido = respuesta.content.decode()
        self.assertIn('value="%d" selected' % self.funcionario.pk, contenido)
        self.assertIn("5 de 7 disponibles", contenido)
        self.assertNotIn("Seleccione un funcionario para consultar su cupo.", contenido)
        # Las pestañas compartidas conservan el destinatario autorizado en la URL.
        self.assertIn("?funcionario_cupo=%d" % self.funcionario.pk, contenido)

    def test_items_visibles_solo_del_cargo_del_destinatario(self):
        """T3: al elegir responsable, el select de ítems ofrece solo su cargo."""
        mismo_cargo = Item.objects.create(
            nombre="Informes del cargo", cargo=self.cargo, delegacion=self.delegacion)
        for ruta in ("actividades:asignar", "actividades:compromiso_nuevo"):
            with self.subTest(ruta=ruta):
                respuesta = self.client.get(reverse(ruta),
                                            {"funcionario_cupo": self.funcionario.pk})
                seleccion = respuesta.context["form"]["item"]
                self.assertEqual(set(seleccion.field.queryset),
                                 {self.item, mismo_cargo})
                self.assertIn(str(self.item.pk), str(seleccion))
                self.assertNotIn("Informes</option>", str(seleccion))

    def test_post_invalido_de_otro_cargo_conserva_el_error(self):
        """T3: el ítem enviado de otro cargo se conserva para mostrar el error."""
        contenido = self.client.post(reverse("actividades:asignar"), {
            "funcionario": self.funcionario.pk, "item": self.item_otro_cargo.pk,
            "fecha": HOY.isoformat(), "descripcion": "Atención de prueba",
            "accion": "",
        }).content.decode()
        self.assertIn("no corresponde al cargo", contenido)
        self.assertIn('value="%d" selected' % self.item_otro_cargo.pk, contenido)

    def test_get_asignar_con_pk_ajeno_o_invalido_mantiene_cupo_neutro(self):
        """Un PK fabricado, ajeno o mal formado no consulta ni reporta cupo."""
        ajeno = crear_usuario("funcionario.b@example.com", Rol.FUNCIONARIO,
                              self.otra_delegacion, self.cargo)
        casos = [ajeno.pk, 99999, "abc", "0", "-3"]
        for valor in casos:
            with self.subTest(pk=valor):
                respuesta = self.client.get(reverse("actividades:asignar"),
                                            {"funcionario_cupo": valor})
                self.assertEqual(respuesta.status_code, 200)
                contenido = respuesta.content.decode()
                self.assertIn("Seleccione un funcionario para consultar su cupo.", contenido)
                self.assertNotIn("de 7 disponibles", contenido)
                self.assertNotIn("?funcionario_cupo=", contenido)

    def test_compromiso_nuevo_delegado_muestra_cupo_real_del_destinatario(self):
        """S1: la pestaña de solicitud comparte el mismo cupo real."""
        self._crear_solicitudes_hoy(1)
        respuesta = self.client.get(reverse("actividades:compromiso_nuevo"),
                                    {"funcionario_cupo": self.funcionario.pk})
        self.assertEqual(respuesta.status_code, 200)
        contenido = respuesta.content.decode()
        self.assertIn('value="%d" selected' % self.funcionario.pk, contenido)
        self.assertIn("6 de 7 disponibles", contenido)
        self.assertNotIn("Seleccione un funcionario para consultar su cupo.", contenido)

    def test_cupo_reportado_es_idéntico_en_ambas_pestañas(self):
        """S1: el número mostrado es el mismo en las dos pantallas."""
        self._crear_solicitudes_hoy(3)
        for ruta in ("actividades:asignar", "actividades:compromiso_nuevo"):
            with self.subTest(ruta=ruta):
                respuesta = self.client.get(reverse(ruta),
                                            {"funcionario_cupo": self.funcionario.pk})
                self.assertContains(respuesta, "4 de 7 disponibles")

    def test_post_invalido_muestra_errores_y_un_cupo_autorizado(self):
        """S6: el re-render del POST inválido conserva los errores y muestra
        el cupo real del destinatario autorizado; sin número supuesto."""
        respuesta = self.client.post(reverse("actividades:asignar"), {
            "funcionario": self.funcionario.pk, "fecha": HOY.isoformat(),
            "descripcion": "Atención de prueba", "accion": ""})
        self.assertEqual(respuesta.status_code, 200)
        contenido = respuesta.content.decode()
        self.assertIn("Este campo es obligatorio.", contenido)  # ítem vacío
        self.assertIn("7 de 7 disponibles", contenido)
        self.assertEqual(contenido.count("de 7 disponibles"), 1)

    def test_post_invalido_con_pk_fabricado_no_reporta_cupo(self):
        """Un POST con destinatario inexistente vuelve al aviso neutro."""
        respuesta = self.client.post(reverse("actividades:asignar"), {
            "funcionario": "99999", "item": self.item.pk, "fecha": HOY.isoformat(),
            "descripcion": "Atención de prueba", "accion": ""})
        self.assertEqual(respuesta.status_code, 200)
        contenido = respuesta.content.decode()
        self.assertIn("Seleccione un funcionario para consultar su cupo.", contenido)
        self.assertNotIn("de 7 disponibles", contenido)

    def test_opcion_vacia_localizada_solo_en_las_dos_pantallas_unificadas(self):
        """S5: «Seleccione una opción» en los select de ambas pestañas; legado y
        personal conservan la etiqueta previa."""
        periodo = self._contenido("actividades:asignar")
        self.assertEqual(periodo.count("Seleccione una opción"), 2)
        self.assertNotIn("---------", periodo)

        separado = self._contenido("actividades:compromiso_nuevo")
        self.assertEqual(separado.count("Seleccione una opción"), 3)
        self.assertNotIn("---------", separado)

        legada = self._contenido("actividades:solicitud_nueva")
        self.assertNotIn("Seleccione una opción", legada)
        # La etiqueta previa del servidor queda intacta fuera de las dos pestañas.
        self.assertIn("- Select an option -", legada)

        self.client.force_login(self.funcionario)
        propio = self._contenido("actividades:compromiso_nuevo")
        self.assertNotIn("Seleccione una opción", propio)
        self.assertIn("- Select an option -", propio)
