"""Contrato HTTP de la mesa municipal, sin datos de demostración."""
from django.urls import reverse
from agenda.test_tubo_delegacion import TuboDelegacionTests


class TuboReferenciaTests(TuboDelegacionTests):
    def test_composicion_referencia_y_filtros_reales(self):
        for usuario in (self.funcionario, self.delegado):
            self.client.force_login(usuario)
            r = self.abrir()
            for texto in ('Realizadas', 'N.º / ingreso', 'Actividad / solicitud / problema',
                          'Solicitante / territorio', 'Compromiso / plazo', 'Estado / evidencia',
                          'id="tracking-tab"', 'id="history-tab"', 'Sin informar',
                          'name="solicitud_busqueda"', 'name="solicitud_funcionario"',
                          'name="solicitud_territorio"', 'name="solicitud_origen"',
                          'name="solicitud_area"'):
                self.assertContains(r, texto)

    def test_revision_solo_delegado_foto_y_estado_pendiente(self):
        self.client.force_login(self.delegado)
        url = reverse('actividades:solicitud_detalle', args=[self.peer.pk]) + '#revision-evidencia'
        self.assertNotContains(self.abrir(), url)
        self.peer.estado = 'por_verificar'
        self.peer.save(update_fields=['estado'])
        self.assertContains(self.abrir(), url)
        self.peer.foto = ''
        self.peer.save(update_fields=['foto'])
        self.assertNotContains(self.abrir(), url)
        self.client.force_login(self.par)
        self.assertNotContains(self.abrir(), 'Revisar evidencia')
        self.client.force_login(self.funcionario)
        self.assertNotContains(self.abrir(), url)

    def test_ultimo_movimiento_autorizado_y_valores_filtros(self):
        from actividades.solicitudes import MovimientoSolicitud
        MovimientoSolicitud.objects.create(solicitud=self.peer, actor=self.par,
                                            detalle='Avance privado verificable')
        self.peer.territorio = 'Sector municipal'
        self.peer.area_persona = 'Equipo municipal'
        self.peer.origen = 'interna_municipal'
        self.peer.save(update_fields=['territorio', 'area_persona', 'origen'])
        datos = dict(solicitud_busqueda='Contacto colega', solicitud_territorio='municipal',
                     solicitud_area='Equipo', solicitud_origen='interna_municipal',
                     solicitud_funcionario=str(self.par.pk))
        self.client.force_login(self.delegado)
        r = self.abrir(**datos)
        self.assertContains(r, 'Avance privado verificable')
        for valor in ('Contacto colega', 'municipal', 'Equipo'):
            self.assertContains(r, f'value="{valor}"')
        self.assertContains(r, '<option value="interna_municipal" selected>Interna municipal</option>', html=True)
        self.client.force_login(self.funcionario)
        self.assertNotContains(self.abrir(), 'Avance privado verificable')
        self.client.force_login(self.par)
        self.assertContains(self.abrir(), 'Avance privado verificable')
        for usuario in (self.coordinador, self.administrador):
            self.client.force_login(usuario)
            r = self.abrir()
            for texto in ('Avance privado verificable', 'solicitud_funcionario',
                          'solicitud_territorio', 'solicitud_busqueda', 'tubo-ficha-'):
                self.assertNotContains(r, texto)

    def test_leyenda_semantica_de_plazos(self):
        for usuario in (self.funcionario, self.delegado):
            self.client.force_login(usuario)
            r = self.abrir()
            self.assertContains(r, 'aria-label="Leyenda de plazos"')
            for texto in ('Atención', 'Hasta 7 días', 'Trabajo ejecutado'):
                self.assertContains(r, texto)

    def test_trazabilidad_solo_eventos_reales_y_autorizados(self):
        from actividades.solicitudes import MovimientoSolicitud
        from django.utils import timezone

        def ficha(respuesta):
            return respuesta.content.decode().split(
                f'<template id="tubo-ficha-{self.peer.pk}">')[1].split('</template>')[0]

        self.client.force_login(self.delegado)
        html = ficha(self.abrir())
        self.assertIn('aria-label="Trazabilidad de la solicitud"', html)
        self.assertEqual(html.count('data-evento="ingreso"'), 1)
        self.assertNotIn('data-evento="movimiento"', html)
        self.assertIn(timezone.localtime(self.peer.creada_en).strftime('%d-%m-%Y %H:%M'), html)
        movimiento = MovimientoSolicitud.objects.create(
            solicitud=self.peer, actor=self.par, detalle='Movimiento cronológico privado')
        for usuario in (self.delegado, self.par):
            self.client.force_login(usuario)
            html = ficha(self.abrir())
            self.assertEqual(html.count('data-evento="ingreso"'), 1)
            self.assertEqual(html.count('data-evento="movimiento"'), 1)
            self.assertIn('Movimiento cronológico privado', html)
            self.assertIn(timezone.localtime(movimiento.creada_en).strftime('%d-%m-%Y %H:%M'), html)
        self.client.force_login(self.funcionario)
        html = ficha(self.abrir())
        self.assertEqual(html.count('data-evento="ingreso"'), 1)
        self.assertNotIn('data-evento="movimiento"', html)
        self.assertNotIn('Movimiento cronológico privado', html)
        for usuario in (self.coordinador, self.administrador):
            self.client.force_login(usuario)
            self.assertNotContains(self.abrir(), 'Trazabilidad de la solicitud')

    def test_revision_historica_solo_pendiente(self):
        self.client.force_login(self.delegado)
        url = reverse('actividades:validar', args=[self.evidencia.pk])
        self.assertContains(self.abrir(), url)
        for estado in ('aprobada', 'rechazada'):
            self.evidencia.estado = estado
            self.evidencia.save(update_fields=['estado'])
            self.assertNotContains(self.abrir(), url)
