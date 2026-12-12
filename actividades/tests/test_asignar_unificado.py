from django.test import override_settings
from django.urls import reverse

from actividades.tests.base import HOY, BaseActividades


@override_settings(PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"])
class AsignarUnificadoTests(BaseActividades):
    def setUp(self):
        super().setUp()
        self.client.force_login(self.delegado)

    def test_pantalla_asignar_muestra_navegacion_unificada_y_pestana_periodo_activa(self):
        respuesta = self.client.get(reverse("actividades:asignar"))
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "Actividad del período")
        self.assertContains(respuesta, "Solicitud territorial / El Tubo")
        self.assertContains(respuesta, 'class="ui-segmented-tab is-active" aria-current="page"')
        self.assertContains(respuesta, 'class="ui-panel ui-panel--form"')
        self.assertContains(respuesta, 'class="ui-form-grid asignacion-grilla"')
        self.assertContains(respuesta, reverse("actividades:asignar"))
        # T1: la pestaña de entrada separada apunta a Nuevo compromiso.
        self.assertContains(respuesta, reverse("actividades:compromiso_nuevo"))

    def test_pantalla_solicitud_nueva_muestra_navegacion_unificada_y_pestana_solicitud_activa(self):
        respuesta = self.client.get(reverse("actividades:solicitud_nueva"))
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "Actividad del período")
        self.assertContains(respuesta, "Solicitud territorial / El Tubo")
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
        """S2/S3/S4: contenedor centrado, grilla 2 columnas, labels limpios."""
        contenido = self._contenido("actividades:asignar")
        self.assertIn('class="asignacion-contenido"', contenido)
        self.assertIn('class="ui-form-grid asignacion-grilla"', contenido)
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
        self.assertNotIn("data-asignacion-cupo", contenido)
        self.assertNotIn("vinculo-organizacion-icono", contenido)
        self.client.force_login(self.funcionario)
        propio = self._contenido("actividades:compromiso_nuevo")
        self.assertIn("ingreso-titulo", propio)
        self.assertNotIn("data-asignacion-cupo", propio)
