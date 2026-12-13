"""Tablero de cargos de Ítems y Metas (S1-S6).

Las pruebas recorren el cliente HTTP autenticado y leen lo que la página construye: la
estructura aditiva ``tablero`` que documenta el contrato de datos y los formularios
existentes (plantilla, metas individuales, restablecer y reconocimientos), cuyas
redirecciones, mensajes y campos siguen siendo los mismos. ``BaseAsignaciones`` aporta la
delegación, los dos cargos, los funcionarios y la plantilla del período abierto.
"""
from datetime import date

from django.test import SimpleTestCase, override_settings
from django.urls import reverse

from agenda.tests.test_portal import confirmar_puntaje
from indicadores.models import AsignacionMetaFuncionario, MetaItem, Periodo
from indicadores.tests.asignaciones_fixtures import BaseAsignaciones
from organizacion.models import FelicitacionReclamo

URL = reverse('indicadores:metas')
CLAVES_DEL_CONTEXTO = (
    'cargos', 'cargo', 'funcionario', 'periodo', 'periodos', 'editable', 'formulario',
    'filas', 'total_peso', 'total', 'total_pct', 'total_nivel', 'error', 'delegacion',
    'delegaciones', 'es_admin', 'personas_ind', 'filas_ind', 'funcionario_ind', 'vista',
    'busqueda', 'resultados', 'cumplimiento', 'referencias', 'error_referencias',
    'total_ind', 'editable_ind', 'actualizado', 'logro_ind', 'tablero',
)


@override_settings(PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])
class TableroMetasTests(BaseAsignaciones):
    def abrir(self, datos=None, usuario=None):
        self.client.force_login(usuario or self.delegado)
        respuesta = self.client.get(URL, {'periodo': self.periodo.pk, **(datos or {})})
        self.assertEqual(respuesta.status_code, 200)
        return respuesta

    def tablero(self, datos=None, usuario=None):
        return self.abrir(datos, usuario).context['tablero']

    def cargo_del_tablero(self, cargo, datos=None):
        return next(c for c in self.tablero(datos)['cargos'] if c['cargo'].pk == cargo.pk)

    def aprobar(self, cantidad=1, item=None):
        for _ in range(cantidad):
            actividad = self.crear_actividad(item=item) if item else self.crear_actividad()
            evidencia = self.crear_evidencia(actividad)
            evidencia.aprobar(self.delegado)
            confirmar_puntaje(evidencia.actividad, self.delegado)

    def felicitacion(self, funcionario=None):
        registro = FelicitacionReclamo.objects.create(
            tipo='felicitacion', fecha=self.periodo.fecha_inicio, asunto='Atención',
            descripcion='Registro de prueba', procedencia='Vecindario',
            funcionario=funcionario or self.funcionario,
            delegacion=self.delegacion, creado_por=self.delegado)
        FelicitacionReclamo.objects.filter(pk=registro.pk).update(
            respaldo='felicitaciones/demo.png')
        return registro

    def filas(self, funcionario):
        return {a.item_id: (a.peso, a.objetivo) for a in AsignacionMetaFuncionario.objects.filter(
            funcionario=funcionario, periodo=self.periodo)}

    # ------------------------------------------------------------------ datos
    def test_agrupa_los_cargos_con_ponderacion_items_y_funcionarios(self):
        cargo = self.cargo_del_tablero(self.cargo)
        self.assertEqual(cargo['items'], 3)                 # activos e inactivos del cargo
        self.assertEqual(cargo['ponderacion'], 100)         # 60 + 30 + 10 de la plantilla
        self.assertEqual(cargo['funcionarios_total'], 2)    # la persona inactiva no cuenta
        self.assertEqual(len(cargo['filas']), 2)
        otro = self.cargo_del_tablero(self.otro_cargo)
        self.assertEqual((otro['items'], otro['ponderacion']), (2, 0))
        self.assertEqual(otro['funcionarios_total'], 1)
        self.assertEqual(self.tablero()['cargos_activos'], 2)
        # La card de la plantilla marca en rojo la ponderación distinta de 100 %.
        html = self.abrir().content.decode()
        self.assertIn('100% ponderado', html)
        self.assertIn('mt-pill-alerta', html)

    def test_cumplimiento_del_cargo_promedia_los_resultados_con_meta(self):
        self.guardar(self.funcionario, {self.item.pk: (60, 2), self.segundo_item.pk: (40, 1)})
        self.aprobar(2)                                     # 2 / 2 sobre el ítem del 60 %
        cargo = self.cargo_del_tablero(self.cargo)
        fila = next(f for f in cargo['filas'] if f['persona'].pk == self.funcionario.pk)
        self.assertEqual((fila['metas'], fila['ponderacion']), (2, 100))
        self.assertEqual((fila['base'], fila['final'], fila['delta']), (60, 60, 0))
        self.assertEqual(fila['nivel'], 'ambar')
        self.assertEqual(fila['iniciales'], 'PF')
        self.assertEqual((cargo['cumplimiento'], cargo['nivel']), (60, 'ambar'))
        tablero = self.tablero()
        self.assertEqual(tablero['cumplimiento'], 60)
        self.assertEqual(tablero['funcionarios_con_meta'], 1)
        # El compañero sin asignaciones no arrastra el resultado del cargo.
        sin_meta = next(f for f in cargo['filas'] if f['persona'].pk == self.funcionario_2.pk)
        self.assertEqual((sin_meta['metas'], sin_meta['final']), (0, 0))

    def test_el_ajuste_de_reconocimientos_mueve_el_final_del_funcionario(self):
        self.guardar(self.funcionario, {self.item.pk: (60, 2), self.segundo_item.pk: (40, 1)})
        self.aprobar(2)
        self.felicitacion()
        fila = next(f for f in self.cargo_del_tablero(self.cargo)['filas']
                    if f['persona'].pk == self.funcionario.pk)
        self.assertEqual((fila['base'], fila['delta'], fila['final']), (60, 10, 70))
        self.assertEqual(fila['nivel'], 'ambar')

    def test_personalizada_compara_con_la_plantilla_de_los_items_activos(self):
        # Plantilla sin ítems inactivos: 60 + 40, para poder copiarla tal cual.
        self.plantilla_inactiva.delete()
        MetaItem.objects.filter(pk=self.plantilla_2.pk).update(peso=40)
        # Valores idénticos a la plantilla: la card no marca la meta como personalizada.
        self.guardar(self.funcionario, {self.item.pk: (60, 10), self.segundo_item.pk: (40, 5)})
        fila = next(f for f in self.cargo_del_tablero(self.cargo)['filas']
                    if f['persona'].pk == self.funcionario.pk)
        self.assertFalse(fila['personalizada'])
        # Un objetivo propio distinto de la plantilla la marca.
        self.guardar(self.funcionario, {self.item.pk: (60, 12), self.segundo_item.pk: (40, 5)})
        fila = next(f for f in self.cargo_del_tablero(self.cargo)['filas']
                    if f['persona'].pk == self.funcionario.pk)
        self.assertTrue(fila['personalizada'])
        self.assertIn('Personalizada', self.abrir({'funcionario': self.funcionario.pk})
                      .content.decode())

    def test_la_navegacion_del_drawer_recorre_solo_el_cargo(self):
        tablero = self.tablero({'funcionario': self.funcionario_2.pk})
        seleccion = tablero['seleccion']
        self.assertEqual(seleccion['cargo'].pk, self.funcionario_2.cargo_id)
        self.assertEqual((seleccion['posicion'], seleccion['total']), (2, 2))
        self.assertEqual(seleccion['anterior'].pk, self.funcionario.pk)
        self.assertIsNone(seleccion['siguiente'])
        html = self.abrir({'funcionario': self.funcionario_2.pk}).content.decode()
        self.assertIn(f'2 de 2 en {self.cargo.nombre}', html)

    def test_conserva_todas_las_claves_del_contexto_anterior(self):
        respuesta = self.abrir({'funcionario': self.funcionario.pk})
        faltantes = [clave for clave in CLAVES_DEL_CONTEXTO if clave not in respuesta.context]
        self.assertEqual(faltantes, [])
        self.assertEqual(respuesta.context['vista'], 'funcionario')
        self.assertEqual(respuesta.context['funcionario_ind'], self.funcionario)
        self.assertEqual(self.abrir({'vista': 'plantilla'}).context['vista'], 'plantilla')

    # ------------------------------------------------------------- escrituras
    def test_guardar_plantilla_desde_el_drawer_conserva_destino_y_mensaje(self):
        self.client.force_login(self.delegado)
        respuesta = self.client.post(URL, {
            'cargo': self.cargo.pk, 'periodo': self.periodo.pk,
            f'peso_{self.item.pk}': '65', f'objetivo_{self.item.pk}': '14',
            f'peso_{self.segundo_item.pk}': '25', f'objetivo_{self.segundo_item.pk}': '6',
        })
        self.assertRedirects(respuesta, f'{URL}?cargo={self.cargo.pk}&periodo={self.periodo.pk}'
                             '&vista=plantilla', fetch_redirect_response=False)
        pagina = self.client.get(respuesta['Location'])
        self.assertContains(pagina, 'Metas de «Cargo demo» guardadas correctamente.')
        self.assertRegex(pagina.content.decode(),
                         r'<dialog[^>]*id="metas-drawer-plantilla"[^>]* open>')
        self.assertEqual(list(MetaItem.objects.filter(periodo=self.periodo, item=self.item)
                              .values_list('objetivo', 'peso')), [(14, 65)])

    def test_guardar_metas_individuales_conserva_destino_y_mensaje(self):
        self.client.force_login(self.delegado)
        respuesta = self.client.post(URL, {
            'accion': 'guardar_individual', 'funcionario': self.funcionario.pk,
            'cargo': self.cargo.pk, 'periodo': self.periodo.pk,
            f'peso_{self.item.pk}': '70', f'objetivo_{self.item.pk}': '9',
            f'peso_{self.segundo_item.pk}': '30', f'objetivo_{self.segundo_item.pk}': '4',
        })
        self.assertRedirects(respuesta, f'{URL}?cargo={self.cargo.pk}&periodo={self.periodo.pk}'
                             f'&funcionario={self.funcionario.pk}#ind-tabla',
                             fetch_redirect_response=False)
        pagina = self.client.get(respuesta['Location'])
        self.assertContains(
            pagina, f'Asignaciones de {self.funcionario.get_full_name()} guardadas correctamente.')
        self.assertEqual(self.filas(self.funcionario),
                         {self.item.pk: (70, 9), self.segundo_item.pk: (30, 4)})
        self.assertRegex(pagina.content.decode(),
                         r'<dialog[^>]*id="metas-drawer-funcionario"[^>]* open>')

    def test_restablecer_conserva_destino_y_mensaje(self):
        MetaItem.objects.filter(periodo=self.periodo, item=self.item).update(peso=60, objetivo=10)
        MetaItem.objects.filter(periodo=self.periodo, item=self.segundo_item).update(
            peso=40, objetivo=5)
        self.guardar(self.funcionario, {self.item.pk: (30, 2), self.segundo_item.pk: (70, 3)})
        self.client.force_login(self.delegado)
        respuesta = self.client.post(URL, {
            'accion': 'restablecer', 'funcionario': self.funcionario.pk,
            'cargo': self.cargo.pk, 'periodo': self.periodo.pk})
        self.assertRedirects(respuesta, f'{URL}?cargo={self.cargo.pk}&periodo={self.periodo.pk}'
                             f'&funcionario={self.funcionario.pk}#ind-tabla',
                             fetch_redirect_response=False)
        pagina = self.client.get(respuesta['Location'])
        self.assertContains(pagina, f'Asignaciones de {self.funcionario.get_full_name()} '
                                    'restablecidas desde la pauta del cargo.')
        self.assertEqual(self.filas(self.funcionario),
                         {self.item.pk: (60, 10), self.segundo_item.pk: (40, 5)})

    def test_guardar_reconocimientos_conserva_destino_y_mensaje(self):
        self.client.force_login(self.delegado)
        respuesta = self.client.post(URL, {
            'accion': 'guardar_reconocimientos', 'funcionario': self.funcionario.pk,
            'periodo': self.periodo.pk, 'minimo_felicitaciones': 3, 'maximo_reclamos': 0})
        self.assertRedirects(respuesta, f'{URL}?periodo={self.periodo.pk}'
                             f'&funcionario={self.funcionario.pk}#metas-reconocimientos',
                             fetch_redirect_response=False)
        pagina = self.client.get(respuesta['Location'])
        self.assertContains(pagina, 'Metas de felicitaciones y reclamos guardadas.')
        self.assertContains(pagina, 'name="minimo_felicitaciones" value="3"')
        self.assertContains(pagina, 'name="maximo_reclamos" value="0"')

    def test_la_ponderacion_fuera_de_cien_sigue_rechazandose_con_400(self):
        self.client.force_login(self.delegado)
        respuesta = self.client.post(URL, {
            'cargo': self.cargo.pk, 'periodo': self.periodo.pk,
            f'peso_{self.item.pk}': '70', f'objetivo_{self.item.pk}': '12',
            f'peso_{self.segundo_item.pk}': '25', f'objetivo_{self.segundo_item.pk}': '6',
        })
        self.assertContains(
            respuesta,
            'Los ponderadores deben sumar exactamente 100 % (ahora suman 105 %).',
            status_code=400)
        self.assertRegex(respuesta.content.decode(),
                         r'<dialog[^>]*id="metas-drawer-plantilla"[^>]* open>')
        self.assertEqual(list(MetaItem.objects.filter(periodo=self.periodo)
                              .order_by('pk').values_list('objetivo', 'peso')),
                         [(10, 60), (5, 30), (3, 10)])

    def test_el_periodo_cerrado_deja_el_tablero_en_solo_lectura(self):
        self.periodo.abierto = False
        self.periodo.save(update_fields=['abierto'])
        respuesta = self.abrir()
        html = respuesta.content.decode()
        self.assertIn('período cerrado: solo lectura', html)
        # El tablero se dibuja igual, pero sin controles de escritura.
        self.assertIn('data-metas-grilla', html)
        self.assertIn(f'data-tablero-cargo="{self.cargo.pk}"', html)
        self.assertFalse(respuesta.context['editable'])
        self.assertNotContains(respuesta, 'data-guardar-plantilla')
        self.assertNotContains(respuesta, 'data-guardar-todo')

    def test_sin_periodo_el_tablero_no_inventa_metas(self):
        Periodo.objects.update(abierto=False)
        respuesta = self.abrir({'periodo': ''})
        self.assertContains(respuesta, 'No hay un período abierto')
        self.assertEqual(respuesta.context['tablero']['funcionarios_con_meta'], 0)
        self.assertFalse(AsignacionMetaFuncionario.objects.exists())

    def test_el_administrador_ve_el_tablero_de_la_delegacion_elegida(self):
        tablero = self.tablero({'delegacion': self.otra_delegacion.pk}, usuario=self.administrador)
        cargos = {c['cargo'].pk: c for c in tablero['cargos']}
        self.assertEqual(set(cargos), {self.cargo.pk})
        self.assertEqual(cargos[self.cargo.pk]['funcionarios_total'], 1)   # solo la persona ajena
        filas = self.abrir({'delegacion': self.otra_delegacion.pk},
                           usuario=self.administrador).content.decode()
        self.assertIn(f'data-fila-persona="{self.funcionario_ajeno.pk}"', filas)
        self.assertNotIn(f'data-fila-persona="{self.funcionario.pk}"', filas)


class SemaforoTableroTests(SimpleTestCase):
    """El semáforo del tablero usa los cortes pedidos, sin tocar el puntaje oficial."""

    def test_cortes_rojo_ambar_verde(self):
        from indicadores.tablero_metas import _nivel_semaforo

        for valor, esperado in ((0, 'rojo'), (49, 'rojo'), (50, 'ambar'),
                                (79, 'ambar'), (80, 'verde'), (120, 'verde')):
            with self.subTest(valor=valor):
                self.assertEqual(_nivel_semaforo(valor), esperado)
