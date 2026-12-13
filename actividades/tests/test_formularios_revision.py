"""Presentación pública de los formularios de revisión."""
from django.urls import reverse
from .base import BaseActividades


class FormulariosRevisionTests(BaseActividades):
    def setUp(self):
        self.client.force_login(self.delegado)
        self.actividad = self.crear_actividad(tipo_declarado='ejecucion', beneficiario_declarado='otro')
        self.evidencia = self.crear_evidencia(self.actividad)
        self.cola = reverse('actividades:cola_validacion')
        self.detalle = f'{self.cola}?actividad={self.actividad.pk}'
        self.puntaje = reverse('actividades:revisar_puntaje', args=[self.actividad.pk])
        self.validar = reverse('actividades:validar', args=[self.evidencia.pk])

    def test_puntaje_identidad_y_decision_neutra_sin_criterios(self):
        """Ambas pantallas muestran identidad y solo la decisión Puntúa/No puntúa."""
        self.evidencia.aprobar(self.delegado)
        for url in (self.detalle, self.puntaje):
            with self.subTest(url=url):
                respuesta = self.client.get(url)
                self.assertContains(respuesta, 'Puntaje asignado a:')
                self.assertContains(respuesta, self.funcionario.get_full_name())
                self.assertNotContains(respuesta, 'La persona atendida no recibe el puntaje')
                self.assertNotContains(respuesta, 'revision-ayuda')
                self.assertContains(respuesta, 'name="puntuar"', count=2)
                self.assertNotContains(respuesta, 'name="tipo"')
                self.assertNotContains(respuesta, 'name="beneficiario"')
                formulario = respuesta.content.decode().split(f'action="{self.puntaje}"', 1)[1].split('</form>', 1)[0]
                self.assertNotIn('<select', formulario)
                self.assertNotContains(respuesta, 'Criterios de la gestión')
                self.assertNotContains(respuesta, 'Declaración:')
                self.assertNotContains(respuesta, 'name="funcionario"')
                self.assertNotContains(respuesta, 'checked')

    def test_error_de_parametros_antiguos_retiene_la_decision(self):
        """Un POST con los parámetros antiguos conserva su validación en el servidor."""
        self.actividad.tipo_declarado = ''
        self.actividad.beneficiario_declarado = ''
        self.actividad.save()
        self.evidencia.aprobar(self.delegado)
        respuesta = self.client.post(self.puntaje, {
            'revision': 1, 'tipo': 'preparacion', 'beneficiario': 'otro',
            'puntuar': 'si', 'mesa': '1'})
        self.assertContains(respuesta, 'Esta gestión está excluida del puntaje.', status_code=409)
        self.assertNotContains(respuesta, '<select', status_code=409)
        self.assertEqual(respuesta.context['form']['puntuar'].value(), 'si')
        self.assertContains(respuesta, 'name="mesa" value="1"', status_code=409)
        self.actividad.refresh_from_db()
        self.assertIsNone(self.actividad.puntuar)
        self.assertEqual(self.actividad.revision_puntaje, 1)

    def test_parametros_antiguos_invalidos_muestran_errores_sin_selectores(self):
        self.evidencia.aprobar(self.delegado)
        respuesta = self.client.post(self.puntaje, {
            'revision': 1, 'puntuar': 'si', 'tipo': 'tipo-invalido',
            'beneficiario': 'atencion-invalida',
        })
        self.assertEqual(respuesta.status_code, 200)
        for campo in ('tipo', 'beneficiario'):
            error, = respuesta.context['form'].errors[campo]
            self.assertContains(respuesta, error)
            self.assertNotContains(respuesta, f'name="{campo}"')
        self.actividad.refresh_from_db()
        self.assertIsNone(self.actividad.puntuar)
        self.assertEqual(self.actividad.revision_puntaje, 1)

    def test_parametros_antiguos_vacios_con_no_puntua_se_guardan(self):
        self.evidencia.aprobar(self.delegado)
        respuesta = self.client.post(self.puntaje, {
            'revision': 1, 'tipo': '', 'beneficiario': '', 'puntuar': 'no'})
        self.assertEqual(respuesta.status_code, 302)
        self.actividad.refresh_from_db()
        self.assertIs(self.actividad.puntuar, False)

    def test_post_solo_con_la_decision_puntua_canonicamente(self):
        """Sin los parámetros antiguos, «Puntúa» confirma la gestión elegible."""
        self.evidencia.aprobar(self.delegado)
        respuesta = self.client.post(self.puntaje, {'revision': 1, 'puntuar': 'si'})
        self.assertEqual(respuesta.status_code, 302)
        self.actividad.refresh_from_db()
        self.assertIs(self.actividad.puntuar, True)
        self.assertEqual((self.actividad.tipo_confirmado, self.actividad.beneficiario_confirmado),
                         ('ejecucion', 'otro'))

    def test_post_no_puntua_sin_parametros_antiguos_no_inventa_confirmaciones(self):
        self.evidencia.aprobar(self.delegado)
        respuesta = self.client.post(self.puntaje, {'revision': 1, 'puntuar': 'no'})
        self.assertEqual(respuesta.status_code, 302)
        self.actividad.refresh_from_db()
        self.assertIs(self.actividad.puntuar, False)
        self.assertEqual((self.actividad.tipo_confirmado, self.actividad.beneficiario_confirmado), ('', ''))

    def test_parametros_antiguos_incompatibles_sigue_excluyendo(self):
        self.evidencia.aprobar(self.delegado)
        respuesta = self.client.post(self.puntaje, {
            'revision': 1, 'puntuar': 'si', 'tipo': 'preparacion', 'beneficiario': 'otro'})
        self.assertContains(respuesta, 'Esta gestión está excluida del puntaje.', status_code=409)
        respuesta = self.client.post(self.puntaje, {
            'revision': 1, 'puntuar': 'si', 'tipo': '', 'beneficiario': ''})
        self.assertContains(respuesta,
                            'Para puntuar, confirme ejecución final y atención no delegada.', status_code=409)
        self.actividad.refresh_from_db()
        self.assertIsNone(self.actividad.puntuar)
        self.assertEqual(self.actividad.revision_puntaje, 1)

    def test_evidencia_etiqueta_ayuda_y_acciones_en_ambas_pantallas(self):
        for url in (self.detalle, self.validar):
            with self.subTest(url=url):
                respuesta = self.client.get(url)
                self.assertContains(respuesta, 'for="revision-observacion"')
                self.assertContains(respuesta, 'id="revision-observacion"')
                self.assertContains(respuesta, 'Obligatoria para rechazar')
                self.assertContains(respuesta, 'value="aprobar"')
                self.assertContains(respuesta, 'value="rechazar"')
                self.assertContains(respuesta, reverse('actividades:archivo_evidencia', args=[self.evidencia.pk]))
