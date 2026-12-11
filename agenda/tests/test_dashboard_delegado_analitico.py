"""Public contracts for the separate analytical dashboard."""
from datetime import date

from django.urls import reverse

from actividades.models import Evidencia
from actividades.validadores import ATENCION_NO_DELEGADA, EJECUCION
from cuentas.models import Ausencia
from indicadores.models import Periodo

from actividades.tests.base import BaseActividades, crear_asignacion, crear_usuario
from cuentas.validadores import Rol


class DashboardDelegadoAnaliticoTests(BaseActividades):
    dashboard_url = '/agenda/delegado/dashboard/'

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
        self.assertTrue('4 acreditadas · Meta ajustada: 8 · Faltan: 6' in response.text,
                        'Falta el resumen de crédito, meta ajustada y brecha por asignación.')
        self.assertContains(response, '<td>7</td><td>1</td><td>6</td><td>5</td>', html=True)
        self.assertContains(response, '<td>1</td><td>3</td><td>0</td><td>0</td>', html=True)

    def test_priority_selection_keeps_other_items_and_matches_current_assignment_totals(self):
        colega = crear_usuario('informes@example.com', Rol.FUNCIONARIO, self.delegacion, self.otro_cargo)
        crear_asignacion(self.funcionario, self.item, objetivo=4)
        crear_asignacion(colega, self.item_otro_cargo, objetivo=9)
        self.client.force_login(self.delegado)
        response = self.client.get(self.dashboard_url, {'periodo': self.periodo.pk, 'item': self.item.pk})
        item_url = f'?periodo={self.periodo.pk}&amp;item={self.item.pk}'
        sibling_url = f'?periodo={self.periodo.pk}&amp;item={self.item_otro_cargo.pk}'
        self.assertContains(response, 'aria-label="Resumen de metas del equipo"', status_code=200)
        self.assertContains(response, '<p class="metas-alcance">Resumen de todos los ítems para el período y el cargo seleccionados.</p>', html=True)
        self.assertContains(response, f'href="{item_url}" aria-current="true"')
        self.assertContains(response, f'href="{sibling_url}"')
        self.assertContains(response, f'<h3 id="dashboard-item-detalle">{self.item.nombre}</h3>', html=True)
        self.assertContains(response, '0 acreditadas · Meta ajustada: 4 · Faltan: 4', count=2)
        self.assertContains(response, '<summary>Cómo se calculan las brechas</summary>', html=True)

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
        self.assertContains(response, '<tr><th scope="row">01/10/2026</th><td>1</td><td>1</td></tr>', html=True)
        self.assertContains(response, '<tr><th scope="row">08/10/2026</th><td>1</td><td>2</td></tr>', html=True)
        self.assertNotContains(response, '<th scope="row">09/10/2026</th>', html=True)
        self.assertNotContains(response, '<th scope="row">02/10/2026</th>', html=True)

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
        self.assertContains(response, 'equipo activo actual')
        self.assertContains(response, f'<option value="{self.item.pk}" selected>{self.item.nombre}</option>',
                            html=True)
        self.assertContains(response, '<td>0</td><td>0</td><td>0</td><td>22</td>', html=True)
        self.assertContains(response, '<td>Sin meta</td><td>—</td><td>—</td><td>0</td>', html=True)
        self.assertNotContains(response, self.item_otro_cargo.nombre)
        for persona in (self.funcionario, sin_meta):
            perfil = reverse('agenda:funcionario_detalle', args=[persona.pk]) + f'?periodo={cerrado.pk}'
            self.assertContains(response, f'href="{perfil}"')
            self.assertEqual(self.client.get(perfil).status_code, 200)
        for destino in (reverse('indicadores:metas') + f'?periodo={cerrado.pk}',
                        reverse('actividades:cola_validacion')):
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
