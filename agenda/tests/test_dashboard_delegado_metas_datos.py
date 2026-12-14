"""Presentation data at the public delegate dashboard, with a fixed local day."""
from datetime import date
import re
from unittest.mock import patch

from django.urls import reverse

from actividades.models import CorreccionActividad, Evidencia
from actividades.tests.base import BaseActividades, crear_asignacion, crear_usuario
from actividades.validadores import ATENCION_NO_DELEGADA, EJECUCION
from cuentas.models import Ausencia
from cuentas.validadores import Rol
from indicadores.models import Item


class DashboardMetasDatosTests(BaseActividades):
    def setUp(self):
        self.client.force_login(self.delegado)
        self.periodo.fecha_fin = date(2026, 10, 7)  # five weekdays
        self.periodo.save(update_fields=['fecha_fin'])

    def metas(self, dia=5, mes=10, **params):
        with patch('django.utils.timezone.localdate', return_value=date(2026, mes, dia)):
            response = self.client.get('/agenda/delegado/dashboard/', params)
        self.assertEqual(response.status_code, 200)
        return response.context['metas']

    def evidencia(self, dia, aprobada=False, **kwargs):
        actividad = self.crear_actividad(fecha=date(2026, 10, dia), puntuar=True,
                                         tipo_confirmado=EJECUCION,
                                         beneficiario_confirmado=ATENCION_NO_DELEGADA, **kwargs)
        evidencia = self.crear_evidencia(actividad)
        if aprobada:
            evidencia.estado = Evidencia.Estado.APROBADA
            evidencia.save(update_fields=['estado'])
        return actividad

    def test_cutoff_uses_individual_floors_and_does_not_change_official_credits(self):
        colega = crear_usuario('colega@example.com', Rol.FUNCIONARIO, self.delegacion, self.cargo)
        crear_asignacion(self.funcionario, self.item, objetivo=9)
        crear_asignacion(colega, self.item, objetivo=3)
        Ausencia.objects.create(funcionario=self.funcionario, fecha_inicio=date(2026, 10, 1), dias=2,
                                registrado_por=self.delegado, motivo=Ausencia.Motivo.VACACIONES)
        for dia in (1, 2, 5):
            self.evidencia(dia, True, funcionario=colega)
        futura = self.evidencia(6, True)
        metas = self.metas(solo_brecha='1')
        total = metas['total']
        self.assertEqual((total['meta'], total['avance'], total['referencia'], total['brecha'], total['falta']),
                         (9, 3, 4, 3, 6))
        self.assertEqual((total['bajo_ritmo'], total['asignaciones'], metas['dias_habiles_restantes']), (1, 2, 2))
        self.assertEqual(len(metas['asignaciones']), 1)
        fila, = metas['asignaciones']
        self.assertEqual((fila['persona'], fila['meta_original'], fila['meta'], fila['ausentes']),
                         (self.funcionario, 9, 6, 2))
        self.assertEqual(fila['barra'], {'acreditadas': 0, 'pendientes': 0, 'referencia': 50})
        grafico = metas['reconstruccion']
        self.assertEqual(grafico['filas'], [(date(2026, 10, d), 1, n) for n, d in enumerate((1, 2, 5), 1)])
        self.assertEqual((grafico['x_corte'], grafico['maximo'], grafico['fin']), (266, 4, date(2026, 10, 7)))
        self.assertEqual(grafico['trazo'], 'M 0 100 H 0 V 75 H 66 V 50 H 266 V 25')
        self.assertEqual(grafico['trazo_referencia'], 'M 0 100 H 0 V 75 H 66 V 25 H 266 V 0')
        self.assertEqual(list(futura.aprobadas_de(self.funcionario, self.item, self.periodo)), [futura])

    def test_group_and_queue_keep_exact_pairs_and_sort_before_default_selection(self):
        doble = Item.objects.create(nombre=self.item.nombre, cargo=self.cargo, delegacion=self.delegacion)
        colega = crear_usuario('colega@example.com', Rol.FUNCIONARIO, self.delegacion, self.cargo)
        otro = crear_usuario('otro@example.com', Rol.FUNCIONARIO, self.delegacion, self.otro_cargo)
        crear_usuario('sin-meta@example.com', Rol.FUNCIONARIO, self.delegacion, self.cargo)
        crear_asignacion(self.funcionario, self.item, objetivo=4)
        crear_asignacion(colega, doble, objetivo=4)
        crear_asignacion(otro, self.item_otro_cargo, objetivo=20)
        self.evidencia(4, item=doble, funcionario=colega)
        self.evidencia(3, item=doble)  # valid item and person, but not a valid pair
        correccion = self.evidencia(5)
        CorreccionActividad.objects.create(actividad=correccion, actor=self.delegado,
                                           motivo='Se requiere aclaración', foto_original='evidencia.png')
        ajeno = crear_usuario('ajeno@example.com', Rol.FUNCIONARIO, self.otra_delegacion, self.cargo)
        self.evidencia(5, item=self.item_otra_delegacion, funcionario=ajeno)
        self.periodo.fecha_fin = date(2026, 10, 8)
        self.periodo.save(update_fields=['fecha_fin'])
        self.evidencia(8)
        self.periodo.fecha_fin = date(2026, 10, 7)
        self.periodo.save(update_fields=['fecha_fin'])
        por_brecha = self.metas()
        self.assertEqual(por_brecha['item'], self.item_otro_cargo)
        self.assertEqual(por_brecha['sin_meta_total'], 1)
        self.assertEqual(self.metas(orden='cierre')['item'], self.item_otro_cargo)
        self.assertEqual(self.metas(orden='evidencias')['item'], self.item)
        metas = self.metas(orden='evidencias', cargo=self.cargo.pk, solo_brecha='1')
        self.assertEqual(metas['item'], self.item)
        self.assertEqual(len(metas['items']), 1)
        detalle = metas['detalle']
        self.assertEqual((detalle['item_ids'], detalle['pendientes'], detalle['asignaciones']),
                         ((self.item.pk, doble.pk), 1, 2))
        self.assertEqual(metas['sin_meta_total'], 1)
        self.assertEqual(metas['total']['pendientes'], 1)
        self.assertEqual(detalle['barra'], {'acreditadas': 0, 'pendientes': 12, 'referencia': 50})
        self.assertIn(f'item={self.item.pk}&solo_brecha=1', detalle['url'])
        self.assertEqual(metas['revision_url'], reverse('actividades:cola_validacion') + '?estado=evidencia')
        self.assertEqual(self.metas(item=doble.pk)['item'], self.item)
        self.assertTrue(self.metas(item=self.item_otra_delegacion.pk)['filtros_descartados'])

    def test_sorting_the_priority_list_preserves_the_selected_item(self):
        otro = crear_usuario('otro-orden@example.com', Rol.FUNCIONARIO, self.delegacion,
                             self.otro_cargo)
        crear_asignacion(otro, self.item_otro_cargo, objetivo=20)
        crear_asignacion(self.funcionario, self.item, objetivo=4)
        url = reverse('agenda:dashboard_analitico')
        with patch('django.utils.timezone.localdate', return_value=date(2026, 10, 5)):
            self.assertEqual(self.client.get(url, {'orden': 'cierre'}).context['metas']['item'],
                             self.item_otro_cargo)
            inicial = self.client.get(url, {'item': self.item.pk})
            self.assertEqual(inicial.status_code, 200)
            self.assertEqual(inicial.context['metas']['item'], self.item)
            formulario, = [form for form in re.findall(r'<form\b[^>]*>.*?</form>',
                                                       inicial.content.decode(), re.S)
                           if 'id="metas-orden"' in form]
            params = dict(re.findall(r'<input type="hidden" name="([^"]+)" value="([^"]*)"',
                                     formulario))
            params['orden'] = 'cierre'
            ordenada = self.client.get(url, params)
        self.assertEqual(ordenada.status_code, 200)
        self.assertEqual(ordenada.context['metas']['orden'], 'cierre')
        self.assertEqual(ordenada.context['metas']['items'][0]['item'], self.item_otro_cargo)
        self.assertEqual(ordenada.context['metas']['item'], self.item)

    def test_zero_data_and_noncurrent_queue(self):
        crear_asignacion(self.funcionario, self.item, objetivo=4)
        self.evidencia(4)
        futuro = self.metas(dia=30, mes=9)
        self.assertEqual(futuro['estado_periodo'], 'futuro')
        self.assertIsNone(futuro['total']['bajo_ritmo'])
        self.assertIsNone(futuro['detalle']['barra'])
        self.assertIsNone(futuro['total']['pendientes'])
        self.assertIsNone(futuro['revision_url'])
        hoy = self.metas(dia=4)
        self.assertEqual(hoy['reconstruccion']['trazo'], 'M 0 100 H 200')
        self.assertEqual(hoy['reconstruccion']['filas'], [])
        anterior = self.metas(dia=8)
        self.assertEqual(anterior['estado_periodo'], 'reconstruccion')
        self.assertEqual(anterior['corte'], date(2026, 10, 7))
        self.assertIsNone(anterior['total']['pendientes'])
        self.assertIsNone(anterior['revision_url'])
        self.assertEqual(anterior['reconstruccion']['x_corte'], 400)
