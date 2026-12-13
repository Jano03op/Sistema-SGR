"""Public contracts for the separate analytical dashboard."""
from datetime import date
from unittest.mock import patch

from django.urls import reverse

from actividades.models import Evidencia
from actividades.validadores import ATENCION_NO_DELEGADA, EJECUCION
from cuentas.models import Ausencia
from indicadores.models import Periodo

from actividades.tests.base import BaseActividades, crear_asignacion, crear_usuario
from cuentas.validadores import Rol


class DashboardDelegadoAnaliticoTests(BaseActividades):
    dashboard_url = '/agenda/delegado/dashboard/'

    def setUp(self):
        self.enterContext(patch('django.utils.timezone.localdate', return_value=date(2026, 10, 15)))

    def test_reference_controls_and_zero_chart_with_current_queue(self):
        crear_asignacion(self.funcionario, self.item, objetivo=12)
        self.client.force_login(self.delegado)
        response = self.client.get(self.dashboard_url, {'cargo': self.cargo.pk})
        for caption in ('Se compara cada meta individual', 'Pendientes en el alcance actual',
                        'No cuentan como 0 %', 'Cierre del período: 31 dic'):
            self.assertContains(response, caption)
        self.assertNotContains(response, 'id="dashboard-item"')
        self.assertContains(response, '<noscript><button type="submit" class="btn sec">Aplicar filtros</button></noscript>', html=True)
        # S1: el encabezado muestra Limpiar solo con un filtro distinto al valor por defecto.
        self.assertContains(response, '<a class="btn sec" href="?" aria-label="Limpiar filtros">Limpiar</a>', html=True)
        self.assertContains(response, 'name="orden"')
        self.assertNotContains(response, 'como tabla')
        self.assertNotContains(response, '<details open')
        self.assertContains(response, 'Asignaciones (1)')
        self.assertContains(response, 'Curva de ritmo')
        self.assertRegex(response.text, r'class="metas-serie-avance metas-serie-avance--(rojo|ambar|verde)" d="M 0 100 H [1-9][0-9]*"')
        self.assertContains(response, 'class="metas-serie-referencia"')
        self.assertContains(response, 'class="metas-serie-corte"')
        cola = reverse('actividades:cola_validacion') + '?estado=evidencia'
        self.assertContains(response, '<div><dt>Por revisar</dt><dd class="metas-neutro">0</dd></div>', html=True)
        self.assertContains(response, f'<p class="metas-nota">El ritmo es una referencia de días hábiles calculada por asignación, no el puntaje oficial de SGR. La <a href="{cola}">cola general de validación</a> abarca más que este ítem y filtro.</p>', html=True)
        self.assertNotContains(response, '0 días hábiles de ausencia')
        self.assertContains(response, f'<input type="hidden" name="item" value="{self.item.pk}">', html=True)

    def test_order_defaults_to_highest_and_gap_filter_keeps_selection(self):
        colega = crear_usuario('informes@example.com', Rol.FUNCIONARIO, self.delegacion, self.otro_cargo)
        crear_asignacion(self.funcionario, self.item, objetivo=4)
        crear_asignacion(colega, self.item_otro_cargo, objetivo=1)
        self.client.force_login(self.delegado)
        response = self.client.get(self.dashboard_url, {'orden': 'cierre'})
        self.assertContains(response, f'<h3 id="dashboard-item-detalle">{self.item.nombre}</h3>', html=True)
        response = self.client.get(self.dashboard_url, {
            'orden': 'cierre', 'item': self.item_otro_cargo.pk, 'solo_brecha': '1',
        })
        self.assertContains(response, f'<h3 id="dashboard-item-detalle">{self.item_otro_cargo.nombre}</h3>', html=True)
        self.assertContains(response, 'No hay asignaciones con brecha al corte.')
        self.assertNotContains(response, 'class="metas-asignacion"')
        self.assertContains(response, f'?periodo={self.periodo.pk}&amp;orden=cierre&amp;item={self.item.pk}&amp;solo_brecha=1')

    def test_header_and_views_drop_redundant_prose_but_keep_controls(self):
        crear_asignacion(self.funcionario, self.item, objetivo=4)
        self.client.force_login(self.delegado)
        for vista in ('metas', 'funcionarios', 'agenda'):
            with self.subTest(vista=vista):
                respuesta = self.client.get(self.dashboard_url,
                                            {} if vista == 'metas' else {'vista': vista})
                self.assertContains(respuesta, self.delegacion.nombre)
                self.assertNotContains(respuesta, 'Seguimiento de solo lectura')
                self.assertContains(respuesta, 'Dashboard del delegado')
                self.assertNotRegex(respuesta.text,
                                    r'<strong>[^<]+ · (?:Abierto|Cerrado)</strong>\s*<span>\(')
                self.assertNotContains(respuesta, 'equipo activo actual')
                self.assertNotContains(respuesta, 'no es una foto del equipo al cierre')
                self.assertContains(respuesta, 'aria-current="page"')
                self.assertContains(respuesta, 'class="btn sec"')
        metas = self.client.get(self.dashboard_url)
        self.assertContains(metas, 'aria-label="Ítems y metas"')
        self.assertContains(metas, 'No cuentan como 0 %')
        self.assertNotContains(metas, 'aria-label="Limpiar filtros"')
        self.assertContains(self.client.get(self.dashboard_url, {'cargo': self.cargo.pk}),
                            '<a class="btn sec" href="?" aria-label="Limpiar filtros">Limpiar</a>', html=True)
        self.assertContains(metas, 'data-metodologia-abrir="dashboard-metodologia"')
        self.assertContains(metas, '<dialog class="dashboard-metodologia" id="dashboard-metodologia"')
        self.assertContains(metas, 'Cómo se calculan las brechas')
        for texto in ('¿Qué metas necesitan seguimiento?', 'Localiza la brecha',
                      'Resumen de todos los ítems', '· Todos los cargos',
                      'Sin asignación para el alcance consultado'):
            self.assertNotContains(metas, texto)
        personal = self.client.get(self.dashboard_url, {'vista': 'funcionarios'})
        self.assertNotContains(personal, 'Orden de mayor a menor')
        agenda = self.client.get(self.dashboard_url, {'vista': 'agenda'})
        self.assertNotContains(agenda, 'agrupados por fecha límite')

    def test_anonymous_request_requires_login(self):
        response = self.client.get(self.dashboard_url)
        self.assertRedirects(response, f'/login/?next={self.dashboard_url}',
                             fetch_redirect_response=False)

    def test_dashboard_is_exclusive_to_delegates(self):
        for user in (self.funcionario, self.coordinador, self.administrador):
            with self.subTest(rol=user.rol):
                self.client.force_login(user)
                self.assertEqual(self.client.get(self.dashboard_url).status_code, 403)

    def test_dashboard_does_not_replace_existing_home_routes(self):
        self.client.force_login(self.delegado)
        for name in ('cuentas:inicio', 'agenda:dashboard'):
            with self.subTest(route=name):
                response = self.client.get(reverse(name))
                self.assertEqual(response.status_code, 200)
                self.assertTemplateUsed(response, 'cuentas/home_delegado.html')

    def test_item_goals_are_limited_to_the_authenticated_delegation(self):
        foreign_official = crear_usuario('otro-equipo@example.com', Rol.FUNCIONARIO,
                                         self.otra_delegacion, self.cargo)
        crear_asignacion(self.funcionario, self.item, objetivo=9)
        crear_asignacion(foreign_official, self.item_otra_delegacion, objetivo=25)
        self.client.force_login(self.delegado)
        response = self.client.get(self.dashboard_url, {
            'periodo': self.periodo.pk, 'delegacion': self.otra_delegacion.pk,
        })
        self.assertContains(response, 'Ítems y metas', status_code=200)
        self.assertContains(response, self.item.nombre)
        self.assertNotContains(response, self.item_otra_delegacion.nombre)

    def test_adjusted_goals_count_only_credited_work_without_offsetting_personal_gaps(self):
        self.periodo.fecha_fin = date(2026, 10, 16)
        self.periodo.save(update_fields=['fecha_fin'])
        colega = crear_usuario('colega@example.com', Rol.FUNCIONARIO, self.delegacion, self.cargo)
        crear_asignacion(self.funcionario, self.item, objetivo=12)
        crear_asignacion(colega, self.item, objetivo=1)
        Ausencia.objects.create(funcionario=self.funcionario, fecha_inicio=date(2026, 10, 1), dias=7,
                                registrado_por=self.delegado, motivo=Ausencia.Motivo.VACACIONES)
        for persona in (self.funcionario, colega, colega, colega):
            actividad = self.crear_actividad(funcionario=persona, puntuar=True,
                                            tipo_confirmado=EJECUCION,
                                            beneficiario_confirmado=ATENCION_NO_DELEGADA)
            evidencia = self.crear_evidencia(actividad)
            evidencia.estado = Evidencia.Estado.APROBADA
            evidencia.save(update_fields=['estado'])
        self.crear_evidencia(self.crear_actividad(puntuar=True, tipo_confirmado=EJECUCION,
                                                 beneficiario_confirmado=ATENCION_NO_DELEGADA))
        self.client.force_login(self.delegado)
        response = self.client.get(self.dashboard_url, {'item': self.item.pk})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '4/8 acreditadas')
        self.assertContains(response, 'Meta 12 → 7 · ref.')
        self.assertContains(response, '5 días hábiles de ausencia')
        self.assertContains(response, '<strong>1/7 acreditadas</strong>', html=True)
        self.assertContains(response, '<strong>3/1 acreditadas</strong>', html=True)
        self.assertContains(response, 'faltan 6 al cierre')
        self.assertContains(response, 'faltan 0 al cierre')

    def test_priority_selection_keeps_other_items_and_matches_current_assignment_totals(self):
        colega = crear_usuario('informes@example.com', Rol.FUNCIONARIO, self.delegacion, self.otro_cargo)
        crear_asignacion(self.funcionario, self.item, objetivo=4)
        crear_asignacion(colega, self.item_otro_cargo, objetivo=9)
        self.client.force_login(self.delegado)
        response = self.client.get(self.dashboard_url, {'periodo': self.periodo.pk, 'item': self.item.pk})
        item_url = f'?periodo={self.periodo.pk}&amp;orden=brecha&amp;item={self.item.pk}'
        sibling_url = f'?periodo={self.periodo.pk}&amp;orden=brecha&amp;item={self.item_otro_cargo.pk}'
        self.assertContains(response, 'aria-label="Resumen de metas del equipo"', status_code=200)
        self.assertNotContains(response, 'Resumen de todos los ítems para el período y el cargo seleccionados.')
        self.assertContains(response, f'href="{item_url}" aria-current="true"')
        self.assertContains(response, f'href="{sibling_url}"')
        self.assertContains(response, f'<h3 id="dashboard-item-detalle">{self.item.nombre}</h3>', html=True)
        self.assertContains(response, '0/4 acreditadas', count=2)
        self.assertContains(response, '<h3>Cómo se calculan las brechas</h3>', html=True)

    def test_activity_date_reconstruction_matches_current_credits_for_selected_item(self):
        colega = crear_usuario('informes@example.com', Rol.FUNCIONARIO, self.delegacion, self.otro_cargo)
        crear_asignacion(self.funcionario, self.item, objetivo=1)
        crear_asignacion(colega, self.item_otro_cargo, objetivo=3)
        for dia, persona, item, aprobada in (
            (1, self.funcionario, self.item, True),
            (8, self.funcionario, self.item, True),
            (9, self.funcionario, self.item, False),
            (2, colega, self.item_otro_cargo, True),
        ):
            actividad = self.crear_actividad(fecha=date(2026, 10, dia), funcionario=persona, item=item,
                                            puntuar=True, tipo_confirmado=EJECUCION,
                                            beneficiario_confirmado=ATENCION_NO_DELEGADA)
            evidencia = self.crear_evidencia(actividad)
            if aprobada:
                evidencia.estado = Evidencia.Estado.APROBADA
                evidencia.save(update_fields=['estado'])
        self.client.force_login(self.delegado)
        response = self.client.get(self.dashboard_url, {'item': self.item.pk})
        self.assertContains(response, 'Reconstrucción por fecha de actividad', status_code=200)
        self.assertContains(response, 'No es un historial de estados ni una proyección.')
        # Sin tabla: la reconstrucción solo usa fechas reales con créditos acreditados.
        self.assertEqual(response.context['metas']['reconstruccion']['filas'],
                         [(date(2026, 10, 1), 1, 1), (date(2026, 10, 8), 1, 2)])

    def test_closed_period_filters_links_and_distinguishes_zero_from_no_goal(self):
        cerrado = Periodo.objects.create(nombre='Período anterior', fecha_inicio=date(2026, 9, 1),
                                        fecha_fin=date(2026, 9, 30), abierto=False)
        sin_meta = crear_usuario('sin-meta@example.com', Rol.FUNCIONARIO, self.delegacion, self.cargo)
        otro = crear_usuario('otro-cargo@example.com', Rol.FUNCIONARIO, self.delegacion, self.otro_cargo)
        crear_asignacion(self.funcionario, self.item, periodo=cerrado, objetivo=4)
        crear_asignacion(otro, self.item_otro_cargo, periodo=cerrado, objetivo=9)
        Ausencia.objects.create(funcionario=self.funcionario, fecha_inicio=cerrado.fecha_inicio, dias=30,
                                registrado_por=self.delegado, motivo=Ausencia.Motivo.VACACIONES)
        self.client.force_login(self.delegado)
        response = self.client.get(self.dashboard_url, {
            'periodo': cerrado.pk, 'cargo': self.cargo.pk, 'item': self.item.pk,
        })
        self.assertEqual(response.status_code, 200)
        self.assertTrue('Cerrado' in response.text, 'Falta indicar que el período está cerrado.')
        self.assertContains(response, 'no es una foto del equipo al cierre')
        self.assertContains(response, f'<h3 id="dashboard-item-detalle">{self.item.nombre}</h3>', html=True)
        self.assertContains(response, '0/0 acreditadas')
        self.assertNotContains(response, reverse('actividades:cola_validacion') + '?estado=evidencia')
        self.assertContains(response, '<span class="metas-ausencia">22 días hábiles de ausencia</span>', html=True)
        self.assertContains(response, '<summary>Funcionarios sin meta (1)</summary>', html=True)
        self.assertNotContains(response, self.item_otro_cargo.nombre)
        for persona in (self.funcionario, sin_meta):
            perfil = reverse('agenda:funcionario_detalle', args=[persona.pk]) + f'?periodo={cerrado.pk}'
            self.assertContains(response, f'href="{perfil}"')
            self.assertEqual(self.client.get(perfil).status_code, 200)
        for destino in (reverse('indicadores:metas') + f'?periodo={cerrado.pk}',):
            self.assertContains(response, f'href="{destino}"')
            self.assertEqual(self.client.get(destino).status_code, 200)

    def test_forged_filter_ids_do_not_offer_foreign_catalog_or_clear_scope_silently(self):
        crear_asignacion(self.funcionario, self.item)
        self.client.force_login(self.delegado)
        response = self.client.get(self.dashboard_url, {'cargo': self.otro_cargo.pk,
                                                       'item': self.item_otra_delegacion.pk})
        self.assertContains(response, 'Algunos filtros ya no están disponibles')
        self.assertNotContains(response, self.item_otra_delegacion.nombre)
        self.assertNotContains(response, self.otro_cargo.nombre)
        self.assertEqual(self.client.get(self.dashboard_url, {'item': '-1'}).status_code, 400)

    def test_inactive_delegation_rejects_access_and_dashboard_rejects_post(self):
        self.client.force_login(self.delegado)
        self.assertEqual(self.client.post(self.dashboard_url).status_code, 405)
        self.delegacion.activa = False
        self.delegacion.save(update_fields=['activa'])
        self.assertEqual(self.client.get(self.dashboard_url).status_code, 403)
