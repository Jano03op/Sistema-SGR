"""Contrato público de «Mi cumplimiento» (T3, S2–S4) sobre la ficha compartida.

Verifica la salida HTTP real de ``GET /agenda/perfil/``: encabezado compacto con
selector de período autorrecargable, dona SVG accesible con semáforo oficial SGR
(0–120 %, tope visual 100 % y badge de excedente), KPIs 2×2 clickeables con ceros
neutros, tabla única de metas con prórrateo y alineación numérica, ausencias y
reconocimientos reutilizando los partials de la ficha compartida, y trato formal.
"""
import re
from datetime import date
from decimal import Decimal
from pathlib import Path

from django.urls import reverse

from actividades.tests.base import crear_asignacion, crear_usuario
from cuentas.validadores import Rol

from .test_ficha_coordinador_ui import FichaResumenBase, RANGO

CSS_DIR = Path(__file__).resolve().parents[2] / 'agenda' / 'static' / 'agenda'
COLUMNAS_NUMERICAS = ('Ponderador', 'Meta', 'Avance validado', 'Falta')
ENCABEZADOS = ('Ítem',) + COLUMNAS_NUMERICAS + ('Cumplimiento',)
KPIS = ('Aprobadas', 'Pendientes / En revisión', 'Rechazadas', 'Sin evidencia')


def _clases(atributos):
    coincidencia = re.search(r'class="([^"]*)"', atributos)
    return coincidencia.group(1).split() if coincidencia else []


def _texto(html):
    return re.sub(r'<[^>]+>', ' ', html)


class PerfilFuncionarioUIBase(FichaResumenBase):
    def perfil(self, persona=None, **datos):
        self.client.force_login(persona or self.funcionario)
        respuesta = self.client.get(reverse('agenda:perfil'), datos)
        self.assertEqual(respuesta.status_code, 200)
        return respuesta

    def tarjetas_kpi(self, contenido):
        tarjetas = {}
        for bloque in re.findall(r'<li(?:\s[^>]*)?>(.*?)</li>', contenido, re.S):
            texto = _texto(bloque)
            for etiqueta in KPIS:
                if etiqueta not in texto:
                    continue
                dato = re.search(r'class="ficha-kpi-num([^"]*)"[^>]*>\s*(\d+)\s*<', bloque)
                if not dato:
                    continue
                enlace = re.search(r'href="([^"]+)"', bloque)
                tarjetas[etiqueta] = {
                    'valor': dato.group(2),
                    'clases': dato.group(1).split(),
                    'href': enlace.group(1) if enlace else None,
                }
        return tarjetas

    def encabezados_tabla(self, contenido):
        thead = re.search(r'<thead[^>]*>(.*?)</thead>', contenido, re.S)
        self.assertIsNotNone(thead, 'la tabla de metas debe tener thead')
        encabezados = {}
        for atributos, texto in re.findall(r'<th([^>]*)>(.*?)</th>', thead.group(1), re.S):
            encabezados[_texto(texto).strip()] = _clases(atributos)
        return encabezados

    def celdas_del_item(self, contenido, item):
        for fila in re.findall(r'<tr[^>]*>(.*?)</tr>', contenido, re.S):
            if item in fila and '<td' in fila:
                return re.findall(r'<td([^>]*)>(.*?)</td>', fila, re.S)
        self.fail(f'ninguna fila de la tabla muestra el ítem {item!r}')


class EncabezadoYPeriodoTests(PerfilFuncionarioUIBase):
    def test_encabezado_compacto_con_periodo_autorrecargable_y_rango(self):
        respuesta = self.perfil(periodo=self.periodo.pk)
        contenido = self.html(respuesta)
        self.assertIn('<h1 id="ficha-titulo">Mi cumplimiento</h1>', contenido)
        self.assertIn(RANGO, contenido)
        self.assertRegex(contenido, r'<form[^>]*method="get"[^>]*data-ficha-reactivo')
        self.assertIn('<select name="periodo"', contenido)
        self.assertIn(f'value="{self.periodo.pk}" selected', contenido)
        self.assertRegex(contenido, r'<script[^>]*src="[^"]*ficha_coordinador\.js')

    def test_sin_tarjeta_vieja_de_periodo_consultar_tutoriales_ni_mis_actividades(self):
        respuesta = self.perfil()
        contenido = self.html(respuesta)
        for obsoleto in ('periodo-filtro', 'perfil-actividades', 'Consultar',
                         'Tus metas y actividades del período',
                         'Consultar y entregar evidencia'):
            with self.subTest(obsoleto=obsoleto):
                self.assertNotIn(obsoleto, contenido)
        self.assertNotRegex(contenido, r'<h3>\s*Mis actividades\s*</h3>')

    def test_perfil_carga_las_hojas_de_la_ficha_compartida(self):
        contenido = self.html(self.perfil())
        self.assertIn('/static/agenda/ficha_coordinador.css', contenido)
        self.assertIn('/static/agenda/perfil_funcionario.css', contenido)


class DonaYSemaforoTests(PerfilFuncionarioUIBase):
    def test_dona_accesible_con_semaforo_oficial_tope_100_y_badge_extra(self):
        casos = (
            (49, 49, 'r', 'dos-seg-bad'),
            (Decimal('49.6'), 50, 'a', 'dos-seg-warn'),
            (50, 50, 'a', 'dos-seg-warn'),
            (59, 59, 'a', 'dos-seg-warn'),
            (79, 79, 'a', 'dos-seg-warn'),
            (80, 80, 'v', 'dos-seg-ok'),
            (100, 100, 'v', 'dos-seg-ok'),
            (120, 120, 'v', 'dos-seg-ok'),
        )
        for crudo, mostrado, nivel, clase in casos:
            with self.subTest(porcentaje=crudo):
                with self.selector_parchado(self.salida_simulada(crudo)):
                    respuesta = self.perfil()
                contenido = self.html(respuesta)
                self.assertIn('role="meter" aria-label="Cumplimiento ponderado"', contenido)
                self.assertIn(f'aria-valuenow="{mostrado}"', contenido)
                self.assertIn(f'<span class="sem {nivel}">{mostrado}%</span>', contenido)
                self.assertIn(f'class="ficha-dona-arco {clase}"', contenido)
                if mostrado >= 100:
                    self.assertIn('stroke-dasharray="263.90 263.9"', contenido)
                if mostrado > 100:
                    self.assertIn(f'+{mostrado - 100}% extra', contenido)
                else:
                    self.assertNotIn('% extra', contenido)

    def test_etiquetas_de_la_columna_izquierda_y_base_del_cargo(self):
        contenido = self.html(self.perfil())
        for texto in ('Cumplimiento del período', 'Cumplimiento ponderado',
                      'Base de metas', 'Cumplimiento de su cargo', 'Delegación',
                      'Cargo en pauta'):
            with self.subTest(texto=texto):
                self.assertIn(texto, contenido)


class KpisOperativosTests(PerfilFuncionarioUIBase):
    def test_kpis_2x2_clickeables_enlazan_mis_actividades_con_estado_y_periodo(self):
        respuesta = self.perfil(periodo=self.periodo.pk)
        contenido = self.html(respuesta)
        tarjetas = self.tarjetas_kpi(contenido)
        self.assertEqual(set(tarjetas), set(KPIS))
        estados = {
            'Aprobadas': 'aprobada',
            'Pendientes / En revisión': 'pendiente',
            'Rechazadas': 'rechazada',
            'Sin evidencia': 'sin_evidencia',
        }
        base = reverse('actividades:mis_actividades')
        for etiqueta, tarjeta in tarjetas.items():
            with self.subTest(kpi=etiqueta):
                self.assertEqual(tarjeta['valor'], '1')
                self.assertIsNotNone(tarjeta['href'], 'cada KPI debe ser clickeable')
                self.assertIn(f'{base}?estado={estados[etiqueta]}', tarjeta['href'])
                self.assertIn(f'periodo={self.periodo.pk}', tarjeta['href'])
                self.assertNotIn('ficha-kpi-neutro', tarjeta['clases'])
        self.assertIn('num-ok', tarjetas['Aprobadas']['clases'])
        self.assertIn('num-warn', tarjetas['Pendientes / En revisión']['clases'])
        self.assertIn('num-bad', tarjetas['Rechazadas']['clases'])
        self.assertIn('<b>4</b> actividades registradas', contenido)

    def test_todos_los_ceros_son_neutros_con_text_muted_scopeado(self):
        contenido = self.html(self.perfil(persona=self.par))
        tarjetas = self.tarjetas_kpi(contenido)
        self.assertEqual(set(tarjetas), set(KPIS))
        for etiqueta, tarjeta in tarjetas.items():
            with self.subTest(kpi=etiqueta):
                self.assertEqual(tarjeta['valor'], '0')
                self.assertIn('ficha-kpi-neutro', tarjeta['clases'])
                self.assertFalse(set(tarjeta['clases']) & {'num-ok', 'num-warn', 'num-bad'})
        css = (CSS_DIR / 'ficha_coordinador.css').read_text(encoding='utf-8')
        self.assertRegex(css, r'--text-muted:\s*var\(--muted\)')
        self.assertRegex(css, r'color:\s*var\(--text-muted\)')


class MetasDelPeriodoTests(PerfilFuncionarioUIBase):
    def test_tabla_unica_columnas_alineacion_y_prorrateo(self):
        contenido = self.html(self.perfil())
        self.assertEqual(contenido.count('<table'), 1)
        self.assertIn('Metas del período', contenido)
        encabezados = self.encabezados_tabla(contenido)
        self.assertEqual(list(encabezados), list(ENCABEZADOS))
        for etiqueta in COLUMNAS_NUMERICAS:
            self.assertIn('ficha-num', encabezados[etiqueta])
        for etiqueta in ('Ítem', 'Cumplimiento'):
            self.assertNotIn('ficha-num', encabezados[etiqueta])
        celdas = self.celdas_del_item(contenido, self.item.nombre)
        self.assertEqual(len(celdas), 5)
        for atributos, _ in celdas[:4]:
            self.assertIn('ficha-num', _clases(atributos))
        self.assertNotIn('ficha-num', _clases(celdas[4][0]))
        self.assertIn('Base: 4 · ajustada', contenido)
        self.assertIn('<b>33%</b> · 1/3', contenido)
        self.assertIn('aria-valuemax="120"', contenido)
        self.assertIn('dos-seg-bad', contenido)

    def test_meta_completa_en_verde_y_barra_en_escala_120(self):
        completo = crear_usuario('completo.ui@example.com', Rol.FUNCIONARIO,
                                 self.delegacion, self.cargo)
        crear_asignacion(completo, self.item, objetivo=1)
        evidencia = self.crear_evidencia(self.crear_actividad(funcionario=completo))
        evidencia.aprobar(self.delegado)
        from .test_portal import confirmar_puntaje
        confirmar_puntaje(evidencia.actividad, self.delegado)
        contenido = self.html(self.perfil(persona=completo))
        self.assertIn('class="ficha-completa">Completa</span>', contenido)
        self.assertIn('<b>100%</b> · 1/1', contenido)
        self.assertIn('dos-seg-ok', contenido)

    def test_sin_metas_es_estado_vacio_honesto_y_no_un_cero_medido(self):
        contenido = self.html(self.perfil(persona=self.par))
        self.assertIn('Sin metas personales asignadas en el período seleccionado: no cuenta como 0%', contenido)
        self.assertNotIn('<b>0%</b>', contenido)
        self.assertNotRegex(contenido, r'<span class="sem [var]">0%</span>')


class AusenciasYReconocimientosTests(PerfilFuncionarioUIBase):
    def test_ausencias_del_periodo_con_ajuste_y_rango_compacto(self):
        contenido = self.html(self.perfil())
        for fragmento in ('Ausencias del período', '<b>20</b> días hábiles registrados',
                          'Ajuste proporcional aplicado', 'Licencia médica',
                          '05-10-2026 al 01-11-2026', '20 días hábiles'):
            with self.subTest(fragmento=fragmento):
                self.assertIn(fragmento, contenido)
        self.assertNotIn('Sin ajuste en metas', contenido)

    def test_sin_ausencias_estado_vacio_y_badge_sin_ajuste(self):
        contenido = self.html(self.perfil(persona=self.par))
        self.assertIn('<b>0</b> días hábiles registrados', contenido)
        self.assertIn('Sin ajuste en metas', contenido)
        self.assertIn('No registra ausencias en el período seleccionado.', contenido)
        self.assertNotIn('Ajuste proporcional aplicado', contenido)

    def test_reconocimientos_desglose_registros_regla_accesible_y_enlace_discreto(self):
        contenido = self.html(self.perfil())
        for fragmento in ('Base propia', '<b>33%</b>',
                          'Felicitaciones (1 × +10 pts)', '<b>+10 pts</b>',
                          'Reclamos (0 × -30 pts)', '<b>0 pts</b>',
                          'Resultado individual (0–120%)', '<span class="sem r">43%</span>',
                          'Ajuste neto del período', '20-10-2026', 'Felicitación',
                          'Atención ejemplar', 'Ver felicitaciones y reclamos →',
                          'Cada felicitación suma 10 puntos y cada reclamo resta 30'):
            with self.subTest(fragmento=fragmento):
                self.assertIn(fragmento, contenido)
        self.assertIn('<summary aria-label="Explicación de la regla de felicitaciones y reclamos">i</summary>', contenido)
        self.assertNotIn('Gestionar felicitaciones y reclamos', contenido)
        enlace = re.search(r'<a[^>]*href="([^"]+)"[^>]*>\s*Ver felicitaciones y reclamos', contenido)
        self.assertIsNotNone(enlace)
        self.assertIn(f'funcionario={self.funcionario.pk}', enlace.group(1))
        self.assertIn(f'periodo={self.periodo.pk}', enlace.group(1))

    def test_registros_recientes_solo_si_existen(self):
        contenido = self.html(self.perfil(persona=self.par))
        self.assertIn('Felicitaciones (0 × +10 pts)', contenido)
        self.assertIn('Reclamos (0 × -30 pts)', contenido)
        self.assertIn('<b>0 pts</b>', contenido)
        self.assertNotIn('Últimos registros del período', contenido)
        self.assertNotIn('No registra felicitaciones ni reclamos', contenido)


class FormalidadYTokensTests(PerfilFuncionarioUIBase):
    def test_trato_formal_en_el_contenido_de_mi_cumplimiento(self):
        contenido = self.html(self.perfil(periodo=self.periodo.pk))
        articulo = re.search(r'<article[^>]*>.*?</article>', contenido, re.S)
        self.assertIsNotNone(articulo)
        texto = _texto(articulo.group(0))
        self.assertIsNone(re.search(r'\b(tu|tus|te|tienes|puedes|selecciona)\b', texto, re.I),
                          f'quedó tuteo en Mi cumplimiento: {texto[:400]}')

    def test_no_expone_name_codigo_ni_endpoint_nuevo(self):
        contenido = self.html(self.perfil(periodo=self.periodo.pk))
        self.assertNotIn('name="codigo"', contenido)
