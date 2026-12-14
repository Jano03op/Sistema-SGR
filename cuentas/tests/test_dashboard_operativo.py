"""Panel operativo del inicio de Administrador y Coordinador (T1).

Las pruebas pasan por la página pública del inicio: cifras reales del sistema,
comparación con cualquier período anterior, cobertura del catálogo con el mismo
denominador activo para ambos segmentos y desgloses agregados acotados dentro
del panel. Nunca se confía en el rol declarado: cada caso usa una cuenta real.
"""
from datetime import date

from django.test import override_settings
from django.urls import reverse

from actividades.tests.base import BaseActividades, crear_asignacion
from indicadores.models import Periodo
from organizacion.models import CategoriaOrganizacion, OrganizacionComunitaria

TITULO = 'Cumplimiento por delegación'


@override_settings(PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])
class PanelOperativoTests(BaseActividades):
    """Escenario base: delegación A con actividad y catálogo, delegación B sin actividad."""

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.categoria = CategoriaOrganizacion.objects.create(nombre='Junta de vecinos')
        cls.otra_categoria = CategoriaOrganizacion.objects.create(nombre='Club deportivo')
        cls.organizacion = OrganizacionComunitaria.objects.create(
            nombre='Junta de Vecinos Demo', delegacion=cls.delegacion, categoria=cls.categoria)
        cls.organizacion_inactiva = OrganizacionComunitaria.objects.create(
            nombre='Sede Inactiva', delegacion=cls.delegacion, categoria=cls.categoria,
            activa=False)
        cls.organizacion_sin = OrganizacionComunitaria.objects.create(
            nombre='Organización Activa Sin Actividad', delegacion=cls.delegacion,
            categoria=cls.otra_categoria)
        cls.organizacion_otra = OrganizacionComunitaria.objects.create(
            nombre='Club Demo B', delegacion=cls.otra_delegacion, categoria=cls.otra_categoria)
        # Período previo cerrado con una actividad puntuable y dos organizaciones
        # vinculadas: una activa hoy y una inactiva hoy.
        cls.periodo_previo = Periodo.objects.create(
            nombre='Trimestre previo', fecha_inicio=date(2026, 7, 1),
            fecha_fin=date(2026, 9, 30), abierto=True)
        crear_asignacion(cls.funcionario, cls.item, periodo=cls.periodo_previo,
                         objetivo=1, peso=100)

    def setUp(self):
        super().setUp()
        # El período previo se abre, se registra y se cierra como en la operación real.
        self.periodo_previo.abierto = True
        self.periodo_previo.save()
        previa = self.crear_actividad(
            fecha=date(2026, 8, 10), organizacion=self.organizacion)
        self.crear_evidencia(previa).aprobar(self.delegado)
        previa.revisar_puntaje(
            self.delegado, revision=previa.revision_puntaje,
            tipo='ejecucion', beneficiario='otro', puntuar=True)
        self.crear_actividad(fecha=date(2026, 8, 20), organizacion=self.organizacion_inactiva)
        self.periodo_previo.abierto = False
        self.periodo_previo.save()

    def crear_puntuable(self, **cambios):
        """Actividad puntuable del período en curso: evidencia aprobada y punto confirmado."""
        actividad = self.crear_actividad(**cambios)
        self.crear_evidencia(actividad).aprobar(self.delegado)
        actividad.revisar_puntaje(
            self.delegado, revision=actividad.revision_puntaje,
            tipo='ejecucion', beneficiario='otro', puntuar=True)
        return actividad

    def preparar_cumplimiento(self):
        """50 % del resultado personal del funcionario: 1 aprobada sobre una meta de 2."""
        crear_asignacion(self.funcionario, self.item, objetivo=2, peso=100)
        self.crear_puntuable()

    def vincular(self, organizacion, **cambios):
        """Actividad vinculada a una organización del catálogo en el período en curso."""
        return self.crear_actividad(organizacion=organizacion, **cambios)

    def inicio(self, usuario, parametros=None):
        self.client.force_login(usuario)
        return self.client.get(reverse('cuentas:inicio'), parametros or {})

    # --- Roles (S7): solo Administrador y Coordinador; nunca el rol declarado ---

    def test_ambos_roles_globales_ven_el_panel(self):
        for usuario in (self.administrador, self.coordinador):
            with self.subTest(rol=usuario.rol):
                r = self.inicio(usuario)
                self.assertContains(r, TITULO)
                self.assertContains(r, self.periodo.nombre)
                self.assertNotContains(r, 'Panel operativo compartido por el inicio')
        # El Administrador conserva su doble encabezado; el Coordinador usa el
        # encabezado del propio inicio (S1): sin «Seguimiento operativo / Panel de gestión».
        self.assertContains(self.inicio(self.administrador), 'Panel de gestión')
        self.assertNotContains(self.inicio(self.coordinador), 'Panel de gestión')

    def test_otros_roles_y_anonimo_no_ven_el_panel(self):
        for usuario in (self.delegado, self.funcionario):
            with self.subTest(rol=usuario.rol):
                r = self.inicio(usuario)
                self.assertNotContains(r, TITULO)
                self.assertNotContains(r, 'Panel de gestión')
        self.client.logout()
        r = self.client.get(reverse('cuentas:inicio'))
        self.assertEqual(r.status_code, 302)
        self.assertIn(reverse('cuentas:login'), r['Location'])

    # --- Período elegido y comparación (S3): cualquier período anterior ---

    def test_periodo_cerrado_elegido_muestra_sus_cifras(self):
        self.preparar_cumplimiento()
        r = self.inicio(self.administrador, {'periodo': self.periodo_previo.pk})
        self.assertContains(r, 'Trimestre previo')
        self.assertContains(r, 'Cerrado')
        # El panel muestra el cumplimiento del período cerrado, no el del abierto.
        self.assertNotContains(r, '<dd>50</dd>')

    def test_comparacion_con_el_periodo_previo_por_defecto(self):
        self.preparar_cumplimiento()
        r = self.inicio(self.administrador)
        # El período previo más cercano es la opción por defecto de la comparación.
        self.assertContains(
            r, f'<option value="{self.periodo_previo.pk}" selected>Trimestre previo</option>')
        self.assertContains(r, 'Comparación: Trimestre previo')
        # Diferencia de puntos porcentuales en la tabla accesible: 50 - 100.
        self.assertContains(r, '−50 pp')
        # Nota histórica: el cumplimiento se recalcula con la dotación actual.
        self.assertContains(r, 'dotación activa actual')

    def test_comparar_puede_elegir_cualquier_periodo_anterior(self):
        self.preparar_cumplimiento()
        antiguo = Periodo.objects.create(
            nombre='Trimestre antiguo', fecha_inicio=date(2026, 4, 1),
            fecha_fin=date(2026, 6, 30), abierto=False)
        r = self.inicio(self.administrador, {'comparar': antiguo.pk})
        self.assertContains(r, 'Comparación: Trimestre antiguo')
        self.assertContains(r, f'<option value="{antiguo.pk}" selected>Trimestre antiguo</option>')

    def test_comparar_invalido_o_no_anterior_vuelve_al_previo_cercano(self):
        self.preparar_cumplimiento()
        for valor in ('99999', self.periodo.pk, 'sorpresa'):
            with self.subTest(valor=valor):
                r = self.inicio(self.administrador, {'comparar': valor})
                self.assertContains(r, 'Comparación: Trimestre previo')

    def test_el_comparador_se_preserva_en_la_bajada(self):
        self.preparar_cumplimiento()
        antiguo = Periodo.objects.create(
            nombre='Trimestre antiguo', fecha_inicio=date(2026, 4, 1),
            fecha_fin=date(2026, 6, 30), abierto=False)
        r = self.inicio(self.administrador, {'comparar': antiguo.pk})
        self.assertContains(r, f'comparar={antiguo.pk}')

    def test_comparar_off_deja_un_solo_periodo(self):
        self.preparar_cumplimiento()
        r = self.inicio(self.administrador, {'comparar': 'off'})
        self.assertContains(r, 'Sin comparación')
        self.assertNotContains(r, 'Comparación: Trimestre previo')

    # --- Escala compatible con el tope individual de 120 % ---

    def test_la_escala_llega_al_tope_individual_de_120(self):
        crear_asignacion(self.funcionario, self.item, objetivo=1, peso=100)
        self.crear_puntuable()
        self.crear_puntuable()
        r = self.inicio(self.administrador)
        self.assertContains(r, '120 %')
        self.assertContains(r, 'hasta 120 %')

    # --- Filtros acotados ---

    def test_filtro_por_delegacion_limita_cifras_y_detalle(self):
        self.preparar_cumplimiento()
        r = self.inicio(self.administrador, {'delegacion': self.otra_delegacion.pk})
        # Solo la delegación elegida aparece como fila del gráfico.
        self.assertContains(r, 'Personas de la delegación')
        self.assertContains(r, self.otra_delegacion.nombre)
        # La delegación A desaparece del gráfico: sin personas ni cumplimiento propio.
        self.assertNotContains(r, 'Cargo demo</th>')

    def test_filtros_invalidos_se_ignoran_sin_error(self):
        self.preparar_cumplimiento()
        r = self.inicio(self.administrador, {'periodo': '99999', 'delegacion': 'abc',
                                             'categoria': '«', 'comparar': 'sorpresa',
                                             'org_detalle': '«', 'org_delegacion': 'zz',
                                             'estado_detalle': 'no'})
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, self.periodo.nombre)

    # --- Estados de evidencia (S1): desglose agregado dentro del panel ---

    def test_conteos_de_evidencia_y_desglose_agregado(self):
        self.crear_evidencia()                       # pendiente
        self.crear_actividad()                       # sin evidencia
        self.crear_puntuable()                       # aprobada
        rechazada = self.crear_actividad()
        self.crear_evidencia(rechazada).rechazar(self.delegado, 'No corresponde')
        r = self.inicio(self.coordinador)
        self.assertContains(r, 'Evidencias pendientes</dt><dd>1</dd>')
        for estado in ('aprobada', 'pendiente', 'rechazada', 'sin_evidencia'):
            with self.subTest(estado=estado):
                self.assertContains(r, f'estado_detalle={estado}')
        self.assertContains(r, '#dos-detalle-evidencia')

    def test_el_estado_abre_un_desglose_agregado_sin_registros_personales(self):
        self.crear_evidencia()
        self.crear_actividad()
        r = self.inicio(self.coordinador, {'estado_detalle': 'pendiente'})
        self.assertContains(r, 'Desglose agregado')
        self.assertContains(r, 'Pendientes')
        self.assertContains(r, self.delegacion.nombre)
        self.assertContains(r, 'hasta 25')
        # Agregado puro: ni nombres de personas ni códigos de actividad.
        self.assertNotContains(r, 'Prueba Funcionario')
        self.assertNotContains(r, 'ACT-2026')

    def test_el_desglose_por_cargo_cuando_hay_delegacion_elegida(self):
        self.crear_evidencia()
        r = self.inicio(self.coordinador,
                        {'delegacion': self.delegacion.pk, 'estado_detalle': 'pendiente'})
        self.assertContains(r, 'Cargo demo')
        self.assertContains(r, '<td>1</td>')

    def test_el_desglose_de_evidencia_preserva_el_alcance(self):
        self.crear_evidencia()
        r = self.inicio(self.coordinador,
                        {'delegacion': self.delegacion.pk, 'estado_detalle': 'pendiente'})
        self.assertContains(
            r, f'delegacion={self.delegacion.pk}&amp;estado_detalle=pendiente')

    def test_el_desglose_ignora_estados_invalidos(self):
        r = self.inicio(self.coordinador, {'estado_detalle': 'zz'})
        self.assertNotContains(r, 'Desglose agregado')

    def test_el_desglose_mantiene_el_vinculo_etiquetado_al_tubo(self):
        self.crear_evidencia()
        r = self.inicio(self.coordinador, {'estado_detalle': 'pendiente'})
        self.assertContains(r, 'Ver el agregado en el Tubo')

    # --- Cobertura comunitaria por catálogo (S2): un mismo denominador activo ---

    def test_organizaciones_se_cuentan_una_vez_y_bajan_al_listado(self):
        self.vincular(self.organizacion)
        self.vincular(self.organizacion)
        r = self.inicio(self.administrador)
        self.assertContains(r, 'Cobertura comunitaria')
        # Dos actividades, una sola organización: cuenta 1 vez.
        self.assertContains(r, '<td>1</td>')
        # El segmento abre el listado real dentro del panel, no el catálogo general.
        self.assertContains(r, 'org_detalle=vinculo')
        self.assertContains(r, '#dos-detalle-org')
        self.assertNotContains(r, '/organizacion/comunitarias/?')

    def test_cobertura_usa_el_mismo_catalogo_activo_para_ambos_segmentos(self):
        self.vincular(self.organizacion)
        self.vincular(self.organizacion)
        # Vinculada pero inactiva hoy: no entra en ningún segmento de la cobertura.
        self.vincular(self.organizacion_inactiva)
        r = self.inicio(self.administrador, {'delegacion': self.delegacion.pk})
        self.assertContains(r, 'Organizaciones vinculadas</dt><dd>1</dd>')
        # Ambos segmentos parten del catálogo activo: 2 activas, 1 vinculada, 1 sin vínculo.
        self.assertContains(r, '1 con vínculo')
        self.assertContains(r, '1 sin vínculo')
        self.assertContains(r, '50 %')

    def test_el_comparador_excluye_vinculos_fuera_del_catalogo_activo(self):
        # Los dos vínculos del período anterior ya no están en el catálogo activo.
        self.organizacion.activa = False
        self.organizacion.save(update_fields=['activa'])
        r = self.inicio(self.administrador, {'delegacion': self.delegacion.pk})
        self.assertContains(r, 'catálogo de hoy')
        self.assertContains(r, '0 comp. · 0 % · catálogo de hoy')
        self.assertNotContains(r, '2 comp.')

    def test_porcentaje_no_disponible_sin_organizaciones_activas(self):
        self.organizacion.activa = False
        self.organizacion.save(update_fields=['activa'])
        self.organizacion_sin.activa = False
        self.organizacion_sin.save(update_fields=['activa'])
        self.vincular(self.organizacion_inactiva)
        r = self.inicio(self.administrador, {'delegacion': self.delegacion.pk})
        self.assertContains(r, '<td>—</td>')

    def test_cero_real_del_comparador_en_lugar_de_guion(self):
        r = self.inicio(self.administrador)
        self.assertContains(r, '0 comp.')
        self.assertNotContains(r, '— comp.')

    def test_segmento_abre_el_listado_de_organizaciones_vinculadas(self):
        self.vincular(self.organizacion)
        self.vincular(self.organizacion)
        r = self.inicio(self.administrador,
                        {'org_detalle': 'vinculo', 'org_delegacion': self.delegacion.pk})
        self.assertContains(r, 'Organizaciones con vínculo')
        self.assertContains(r, 'Junta de Vecinos Demo')
        self.assertContains(r, 'hasta 25')
        self.assertContains(r, '#dos-detalle-org')

    def test_segmento_sin_vinculo_lista_las_activas_sin_actividad(self):
        self.vincular(self.organizacion)
        r = self.inicio(self.administrador,
                        {'org_detalle': 'sin_vinculo', 'org_delegacion': self.delegacion.pk})
        self.assertContains(r, 'Organizaciones sin vínculo')
        self.assertContains(r, 'Organización Activa Sin Actividad')
        self.assertNotContains(r, 'Junta de Vecinos Demo')
        self.assertNotContains(r, 'Sede Inactiva')

    def test_el_listado_de_organizaciones_esta_acotado_a_25(self):
        for i in range(26):
            org = OrganizacionComunitaria.objects.create(
                nombre=f'Organización Lote {i:02d}', delegacion=self.delegacion,
                categoria=self.categoria)
            self.vincular(org)
        r = self.inicio(self.administrador,
                        {'org_detalle': 'vinculo', 'org_delegacion': self.delegacion.pk})
        self.assertContains(r, 'hasta 25 de 26')
        self.assertNotContains(r, 'Organización Lote 25')

    def test_el_detalle_de_organizaciones_preserva_los_filtros(self):
        self.vincular(self.organizacion)
        r = self.inicio(self.administrador,
                        {'periodo': self.periodo.pk, 'categoria': self.categoria.pk,
                         'org_detalle': 'vinculo', 'org_delegacion': self.delegacion.pk})
        self.assertContains(
            r, f'periodo={self.periodo.pk}&amp;delegacion={self.delegacion.pk}'
               f'&amp;categoria={self.categoria.pk}')

    def test_periodo_cerrado_cuenta_todos_los_registros_vinculados(self):
        # El previo vinculó una activa y una inactiva: se cuentan las dos, sin denominador.
        r = self.inicio(self.administrador, {'periodo': self.periodo_previo.pk})
        self.assertContains(r, '2 con vínculo')
        self.assertNotContains(r, 'Sin vínculo')
        self.assertNotContains(r, 'Cobertura</th>')

    def test_periodo_cerrado_solo_cantidad_vinculada_sin_denominador(self):
        r = self.inicio(self.administrador, {'periodo': self.periodo_previo.pk})
        self.assertContains(r, 'sin denominador')
        self.assertNotContains(r, 'Sin vínculo')

    # --- Detalle de personas con «Sin meta» aparte (L2/L4) ---

    def test_detalle_persona_distingue_sin_meta_del_cero(self):
        self.preparar_cumplimiento()
        r = self.inicio(self.administrador, {'delegacion': self.delegacion.pk})
        self.assertContains(r, 'Sin meta')
        self.assertContains(r, '<td>50 %</td>')

    def test_sin_delegacion_elegida_el_detalle_pide_elegir_una(self):
        r = self.inicio(self.administrador)
        self.assertContains(r, 'Elige una delegación en el gráfico')
        self.assertNotContains(r, 'Personas de la delegación')


@override_settings(PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])
class PanelSinPeriodoTests(BaseActividades):
    """Estado base: sin período abierto; los cerrados siguen siendo elegibles."""

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.periodo.abierto = False
        cls.periodo.save()

    def test_sin_periodo_abierto_muestra_el_filtro_y_los_cerrados(self):
        self.client.force_login(self.administrador)
        r = self.client.get(reverse('cuentas:inicio'))
        self.assertContains(r, 'No hay un período abierto')
        self.assertContains(r, 'Filtros del panel operativo')
        self.assertContains(
            r, f'<option value="{self.periodo.pk}">Trimestre demo · Cerrado</option>')
        self.assertNotContains(r, 'Cobertura comunitaria')
        self.assertNotContains(r, 'Funcionarios sin meta')

    def test_puede_elegirse_un_periodo_cerrado(self):
        self.client.force_login(self.administrador)
        r = self.client.get(reverse('cuentas:inicio'), {'periodo': self.periodo.pk})
        self.assertContains(r, 'Cobertura comunitaria')
        self.assertContains(r, 'Cerrado')

    def test_sin_ningun_periodo_registrado_muestra_el_estado_vacio(self):
        Periodo.objects.all().delete()
        self.client.force_login(self.administrador)
        r = self.client.get(reverse('cuentas:inicio'))
        self.assertContains(r, 'No hay períodos registrados')
        self.assertNotContains(r, 'Filtros del panel operativo')
