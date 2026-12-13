"""Contrato HTTP del tablero de cargos y su resumen individual de Metas."""
from django.test import override_settings
from django.urls import reverse

from indicadores.tests.asignaciones_fixtures import BaseAsignaciones
from organizacion.models import FelicitacionReclamo
from indicadores.tests.test_integracion_plantillas import href_de, parametros


@override_settings(PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])
class MetasDosVistasTests(BaseAsignaciones):
    def abrir(self, **filtros):
        self.client.force_login(self.delegado)
        return self.client.get(reverse('indicadores:metas'), {
            'periodo': self.periodo.pk, 'cargo': self.cargo.pk, **filtros})

    def test_un_solo_drawer_abierto_y_contexto_en_los_enlaces(self):
        individual = self.abrir(funcionario=self.funcionario.pk)
        self.assertRegex(individual.content.decode(),
                         r'<dialog[^>]*id="metas-drawer-funcionario"[^>]* open>')
        self.assertNotRegex(individual.content.decode(),
                            r'<dialog[^>]*id="metas-drawer-plantilla"[^>]* open>')
        pauta = self.abrir(vista='plantilla', funcionario=self.funcionario.pk)
        html = pauta.content.decode()
        self.assertRegex(html, r'<dialog[^>]*id="metas-drawer-plantilla"[^>]* open>')
        self.assertNotRegex(html, r'<dialog[^>]*id="metas-drawer-funcionario"[^>]* open>')
        enlace = parametros(href_de(html, 'Metas por funcionario'))
        self.assertEqual(enlace.get('funcionario'), str(self.funcionario.pk))
        self.assertIn(enlace.get('vista'), (None, 'funcionario'))

    def test_busqueda_ignora_tildes_y_no_cambia_el_detalle_activo(self):
        self.funcionario_2.first_name = 'Ángela'
        self.funcionario_2.save(update_fields=['first_name'])
        respuesta = self.abrir(funcionario=self.funcionario.pk, q='angela')
        self.assertContains(respuesta, '1 resultado')
        self.assertContains(respuesta, self.funcionario_2.get_full_name())
        self.assertContains(
            respuesta,
            f'<h2 id="metas-drawer-funcionario-titulo">{self.funcionario.get_full_name()}</h2>')
        self.assertContains(self.abrir(q='zzzzz'), 'No se encontraron funcionarios')

    def test_tarjetas_muestran_avance_y_dan_acceso_al_funcionario(self):
        self.guardar(self.funcionario, {self.item.pk: (60, 10), self.segundo_item.pk: (40, 5)})
        respuesta = self.abrir()
        self.assertContains(respuesta, 'class="mt-fila"', count=3)
        self.assertContains(respuesta, '2 metas')
        self.assertContains(respuesta, '100% ponderado')
        self.assertContains(respuesta, 'Base 0%')
        self.assertContains(respuesta, 'Sin asignar')
        self.assertRegex(respuesta.content.decode(),
                         rf'<a class="mt-fila" href="[^\"]*funcionario={self.funcionario.pk}(?:&amp;|\")')
        detalle = self.abrir(funcionario=self.funcionario.pk)
        self.assertContains(
            detalle,
            f'<h2 id="metas-drawer-funcionario-titulo">{self.funcionario.get_full_name()}</h2>')
        self.assertRegex(detalle.content.decode(),
                         rf'data-fila-persona="{self.funcionario.pk}"[^>]*aria-current="true"')

    def test_tablas_conservan_solo_las_columnas_del_canvas(self):
        respuesta = self.abrir(funcionario=self.funcionario.pk)
        # Las metas individuales son tarjetas editables, no una tabla con hover de lectura.
        self.assertContains(respuesta, 'class="mt-metas-lista"')
        self.assertEqual(respuesta.content.decode().count('class="mt-meta-card"'),
                         len(respuesta.context['filas_ind']))
        self.assertContains(respuesta, '>Objetivo</span>')
        self.assertContains(respuesta, '>Ponderación</span>')
        self.assertContains(respuesta, 'class="mt-sufijo"', count=2)
        self.assertNotContains(respuesta, 'Aporte ponderado')
        self.assertNotContains(respuesta, 'Cumplimiento individual</th>')
        self.assertNotContains(respuesta, 'Ver plantilla del cargo')
        self.assertNotContains(respuesta, 'value="copiar_faltantes"')
        self.assertContains(respuesta, 'Restablecer plantilla')
        self.assertContains(respuesta, 'aria-label="Desactivar:')
        self.assertContains(respuesta, 'aria-label="Editar:')

    def test_registro_de_ausencias_abre_lista_de_la_persona_y_periodo(self):
        respuesta = self.abrir(funcionario=self.funcionario.pk)
        enlace = href_de(respuesta.content.decode(), 'Ausencias')
        self.assertEqual(enlace, reverse('cuentas:ausencias_list') +
                         f'?funcionario={self.funcionario.pk}&periodo={self.periodo.pk}')
        self.assertEqual(self.client.get(enlace).status_code, 200)

    def test_total_y_ajuste_usan_reconocimientos_del_periodo(self):
        registro = FelicitacionReclamo.objects.create(
            tipo='felicitacion', fecha=self.periodo.fecha_inicio, asunto='Atención',
            descripcion='Registro de prueba', procedencia='Vecindario',
            funcionario=self.funcionario, delegacion=self.funcionario.delegacion,
            creado_por=self.delegado)
        FelicitacionReclamo.objects.filter(pk=registro.pk).update(respaldo='felicitaciones/demo.png')
        respuesta = self.abrir(funcionario=self.funcionario.pk)
        self.assertContains(respuesta, 'id="cumplimiento-total"')
        self.assertContains(respuesta, '>10%</output>')
        self.assertContains(respuesta, '>+10 pts</output>')
