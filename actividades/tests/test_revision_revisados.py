"""Vista de revisados dentro de la mesa de despacho."""
from datetime import timedelta

from django.urls import reverse
from django.utils import timezone

from .base import BaseActividades, HOY


class RevisadosTests(BaseActividades):
    def setUp(self):
        self.cola = reverse('actividades:cola_validacion')
        self.client.force_login(self.delegado)

    def decidida(self, resultado='no', contacto='Contacto demo', telefono='51234567', **cambios):
        actividad = self.crear_actividad(contacto=contacto, telefono=telefono,
                                         tipo_declarado='ejecucion', beneficiario_declarado='otro', **cambios)
        self.crear_evidencia(actividad).aprobar(self.delegado)
        respuesta = self.client.post(reverse('actividades:revisar_puntaje', args=[actividad.pk]),
                                     {'revision': 1, 'puntuar': resultado})
        self.assertEqual(respuesta.status_code, 302)
        return actividad

    def test_todas_solo_suma_pendientes_y_excluye_revisados(self):
        pendiente = self.crear_actividad(descripcion='Pendiente de evidencia')
        self.crear_evidencia(pendiente)
        espera = self.crear_actividad(descripcion='Espera decisión')
        self.crear_evidencia(espera).aprobar(self.delegado)
        revisada = self.decidida(descripcion='Ya revisada')
        respuesta = self.client.get(self.cola)
        codigos = [a.pk for a in respuesta.context['pagina']]
        self.assertEqual(sorted(codigos), sorted([pendiente.pk, espera.pk]))
        self.assertNotIn(revisada.pk, codigos)
        self.assertContains(respuesta, '2 actividades en la cola')
        self.assertContains(respuesta, 'Todas <span>2</span>')
        self.assertContains(respuesta, 'Por verificar <span>1</span>')
        self.assertContains(respuesta, 'Puntaje pendiente <span>1</span>')
        self.assertContains(respuesta, 'Revisados <span>1</span>')
        self.assertNotContains(respuesta, '1 actividad en la cola')

    def test_revisados_ordena_por_decision_mas_reciente_y_muestra_resultado(self):
        antigua = self.decidida(resultado='si', descripcion='Decisión antigua')
        reciente = self.decidida(resultado='no', descripcion='Decisión reciente')
        respuesta = self.client.get(self.cola, {'vista': 'revisados'})
        filas = respuesta.context['pagina'].object_list
        self.assertEqual([a.pk for a in filas], [reciente.pk, antigua.pk])
        contenido = respuesta.content.decode()
        self.assertIn('Revisados <span>2</span>', contenido)
        self.assertIn('Puntúa', contenido)
        self.assertIn('No puntúa', contenido)
        decision = timezone.localtime(reciente.cambios.first().registrado_en).strftime('%d-%m-%Y')
        self.assertIn(decision, contenido)
        self.assertContains(respuesta, '0 actividades en la cola')

    def test_ficha_revisada_es_solo_lectura_con_decision_registrada(self):
        actividad = self.decidida(resultado='no')
        respuesta = self.client.get(self.cola, {'vista': 'revisados', 'actividad': actividad.pk})
        ficha = respuesta.content.decode().split('<article id="revision-detalle"', 1)[1]
        self.assertIn('Decisión registrada', ficha)
        self.assertIn('No puntúa', ficha)
        self.assertIn(self.delegado.get_full_name(), ficha)
        self.assertIn('Sin observaciones', ficha)
        self.assertNotIn('name="puntuar"', ficha)
        self.assertNotIn('Solicitar corrección', ficha)
        self.assertNotIn('Guardar y siguiente', ficha)
        self.assertNotIn('name="accion"', ficha)
        self.assertIn('Ver historial', ficha)

    def test_filtros_de_resultado_periodo_busqueda_y_funcionario(self):
        positiva = self.decidida(resultado='si', descripcion='Tarea al norte')
        negativa = self.decidida(resultado='no', descripcion='Tarea al sur')
        respuesta = self.client.get(self.cola, {'vista': 'revisados', 'resultado': 'si'})
        self.assertEqual([a.pk for a in respuesta.context['pagina']], [positiva.pk])
        respuesta = self.client.get(self.cola, {'vista': 'revisados', 'q': 'sur'})
        self.assertEqual([a.pk for a in respuesta.context['pagina']], [negativa.pk])
        respuesta = self.client.get(self.cola, {'vista': 'revisados', 'responsable': self.funcionario.pk})
        self.assertEqual(len(respuesta.context['pagina']), 2)
        respuesta = self.client.get(self.cola, {'vista': 'revisados', 'periodo': self.periodo.pk})
        self.assertEqual(len(respuesta.context['pagina']), 2)
        from indicadores.models import Periodo
        from datetime import date
        otro = Periodo.objects.create(nombre='Otro período', fecha_inicio=date(HOY.year - 2, 1, 1),
                                      fecha_fin=date(HOY.year - 2, 12, 31), abierto=False)
        respuesta = self.client.get(self.cola, {'vista': 'revisados', 'periodo': otro.pk})
        self.assertEqual(len(respuesta.context['pagina']), 0)

    def test_cambiar_decision_guardada_partiendo_de_la_actual(self):
        actividad = self.decidida(resultado='no')
        actividad.refresh_from_db()
        url = reverse('actividades:revisar_puntaje', args=[actividad.pk])
        formulario = self.client.get(url)
        self.assertContains(formulario, 'Cambiar decisión guardada')
        self.assertContains(formulario, 'Decisión registrada: No puntúa')
        self.assertContains(formulario, 'checked', count=1)
        self.assertContains(formulario, 'Volver a Revisión')
        revision = actividad.revision_puntaje
        self.assertEqual(self.client.post(url, {'revision': revision,
                                                'puntuar': 'si'}).status_code, 302)
        actividad.refresh_from_db()
        self.assertIs(actividad.puntuar, True)
        self.assertEqual(actividad.revision_puntaje, revision + 1)
        decisiones = [c for c in actividad.cambios.all() if c.accion == 'puntaje']
        self.assertEqual(len(decisiones), 2)
        ficha = self.client.get(self.cola, {'actividad': actividad.pk})
        self.assertContains(ficha, 'Decisión guardada: Puntúa')

    def test_historial_de_validaciones_sigue_en_el_encabezado(self):
        respuesta = self.client.get(self.cola, {'vista': 'revisados'})
        self.assertContains(respuesta, reverse('actividades:historial_validaciones'))
