"""Contratos de presentación del Coordinador: grilla y detalle (T2, S2–S5).

Cubre el sidebar sincronizado, el encabezado compacto con un único orden combinado
(conservando los enlaces antiguos con orden y dirección separados), el diálogo
nativo de Metodología, el distintivo solo para delegaciones inactivas, el
singular de «funcionario activo», el filtro interactivo por cargo y el subtexto
del ajuste individual solo cuando es distinto de cero.
"""
import re
from datetime import date
from html.parser import HTMLParser
from pathlib import Path

from django.test import SimpleTestCase, override_settings
from django.urls import reverse

from actividades.tests.base import BaseActividades, crear_asignacion, crear_usuario, imagen_png
from cuentas.validadores import Rol
from indicadores.models import MetaItem
from organizacion.felicitaciones_reclamos import crear
from organizacion.models import Delegacion

from . import test_portal as pruebas_base


class Activos(HTMLParser):
    """Enlaces marcados como página actual (href y clase) en la respuesta."""

    def __init__(self, html):
        super().__init__()
        self.enlaces = []
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        if tag == 'a':
            atributos = dict(attrs)
            if atributos.get('aria-current') == 'page':
                self.enlaces.append((atributos.get('href'), atributos.get('class', '')))


class Controles(HTMLParser):
    """Formularios GET y opciones seleccionadas, agrupadas por nombre de control."""

    def __init__(self, html):
        super().__init__()
        self.formularios = 0
        self.seleccion = {}
        self.actual = None
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        atributos = dict(attrs)
        if tag == 'form' and atributos.get('method', '').lower() == 'get':
            self.formularios += 1
        if tag == 'select':
            self.actual = atributos.get('name') or 'orden_ui'
            self.seleccion.setdefault(self.actual, [])
        elif tag == 'option' and self.actual and 'selected' in atributos:
            self.seleccion[self.actual].append(atributos.get('value'))

    def handle_endtag(self, tag):
        if tag == 'select':
            self.actual = None


def ruta_detalle(pk):
    return f'/agenda/delegaciones/{pk}/'


@override_settings(PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])
class CoordinatorResumenesUITests(BaseActividades):
    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        MetaItem.objects.create(item=cls.item, periodo=cls.periodo, objetivo=4, peso=100)
        crear_asignacion(cls.funcionario, cls.item, objetivo=4)
        cls.par = crear_usuario('par@example.com', Rol.FUNCIONARIO, cls.delegacion, cls.cargo)
        cls.par.first_name = 'Zulema'
        cls.par.save()
        cls.inactiva = Delegacion.objects.create(nombre='Delegación C (demo)')
        cls.inactiva.desactivar()

    def grid(self, **datos):
        self.client.force_login(self.coordinador)
        return self.client.get('/agenda/delegaciones/', datos)

    def detalle(self, **datos):
        self.client.force_login(self.coordinador)
        return self.client.get(ruta_detalle(self.delegacion.pk), datos)

    def aprobar_propia(self):
        """Una aprobada confirmada: la delegación A rinde 25 % y 1 actividad."""
        evidencia = self.crear_evidencia(self.crear_actividad())
        evidencia.aprobar(self.delegado)
        pruebas_base.confirmar_puntaje(evidencia.actividad, self.delegado)
        return evidencia

    def test_sidebar_marca_delegaciones_en_grilla_y_detalle(self):
        self.client.force_login(self.coordinador)
        for ruta in ('/agenda/delegaciones/', ruta_detalle(self.delegacion.pk)):
            with self.subTest(ruta=ruta):
                activos = Activos(self.client.get(ruta).content.decode())
                marcados = {href for href, _ in activos.enlaces}
                self.assertEqual(marcados, {reverse('agenda:delegaciones')})
                self.assertEqual(len(activos.enlaces), 1)
        # El listado de la organización conserva su marca por prefijo (comportamiento previo).
        activos = Activos(self.client.get(reverse('organizacion:delegacion_list')).content.decode())
        self.assertIn(reverse('organizacion:delegacion_list'), {href for href, _ in activos.enlaces})

    def test_tablero_retorna_al_inicio_y_es_el_unico_activo(self):
        self.client.force_login(self.coordinador)
        activos = Activos(self.client.get(reverse('cuentas:inicio')).content.decode())
        self.assertEqual([href for href, _ in activos.enlaces], [reverse('cuentas:inicio')])

    def test_encabezado_compacto_con_dialogo_nativo(self):
        respuesta = self.grid()
        self.assertEqual(respuesta.status_code, 200)
        controles = Controles(respuesta.content.decode())
        self.assertEqual(controles.formularios, 1)
        self.assertEqual(controles.seleccion,
                         {'periodo': [str(self.periodo.pk)], 'orden_ui': ['nombre:asc']})
        self.assertNotContains(respuesta, '<select name="direccion">')
        self.assertContains(respuesta, '<input type="hidden" name="direccion" value="asc">')
        self.assertContains(respuesta,
                            '<noscript><button type="submit" class="btn sec">Actualizar período</button></noscript>')
        self.assertContains(respuesta, '<dialog class="resumen-metodologia" id="resumen-metodologia"', count=1)
        self.assertContains(respuesta, 'data-metodologia-abrir="resumen-metodologia"')
        for etiqueta in ('Nombre A–Z', 'Mayor cumplimiento', 'Menor cumplimiento', 'Más actividades'):
            self.assertContains(respuesta, f'>{etiqueta}</option>')
        self.assertNotContains(respuesta, '<details class="resumen-calculo">')
        self.assertNotContains(respuesta, 'Cómo se calcula')
        # Hojas y comportamiento propios, separados del dashboard.
        self.assertContains(respuesta, 'agenda/resumenes.css?v=resumenes-v3')
        self.assertContains(respuesta, 'agenda/coordinator_resumenes.css')
        self.assertContains(respuesta, 'agenda/coordinator_resumenes.js')

    def test_fechas_junto_al_subtitulo_y_metodologia_en_la_barra(self):
        rango = f'{self.periodo.fecha_inicio:%d-%m-%Y} al {self.periodo.fecha_fin:%d-%m-%Y}'
        for respuesta in (self.grid(), self.detalle()):
            html = respuesta.content.decode()
            self.assertRegex(html, rf'<p class="resumen-subtitulo">Personal activo[^<]+{rango}</p>')
            self.assertEqual(html.count(rango), 1)
            barra = html.split('<div class="resumen-orden">', 1)[1].split('</div>', 1)[0]
            self.assertIn('name="periodo"', barra)
            self.assertIn('data-resumen-orden', barra)
            self.assertIn('data-metodologia-abrir', barra)
            self.assertNotIn(rango, barra)

    def test_orden_combinado_y_enlaces_antiguos_en_grilla(self):
        self.aprobar_propia()  # A: 25 %, 1 funcionario y 1 actividad; B y C: sin personal.
        a, b, c = self.delegacion.pk, self.otra_delegacion.pk, self.inactiva.pk
        casos = [
            ('nombre', 'asc', [a, b, c]),
            ('cumplimiento', 'desc', [a, b, c]),
            ('cumplimiento', 'asc', [b, c, a]),
            ('total', 'desc', [a, b, c]),
            ('funcionarios', 'asc', [b, c, a]),
        ]
        for campo, direccion, lista in casos:
            with self.subTest(campo=campo, direccion=direccion):
                respuesta = self.grid(orden=campo, direccion=direccion)
                self.assertEqual(respuesta.status_code, 200)
                controles = Controles(respuesta.content.decode())
                self.assertEqual(controles.seleccion['orden_ui'], [f'{campo}:{direccion}'])
                self.assertEqual(list(map(int, re.findall(r'data-delegacion="(\d+)"', respuesta.content.decode()))), lista)
        for pedido in ('email', 'mayor_cumplimiento'):
            self.assertEqual(self.grid(orden=pedido).status_code, 400)
        self.assertEqual(self.grid(orden='nombre', direccion='lateral').status_code, 400)

    def test_orden_combinado_en_detalle(self):
        self.aprobar_propia()
        a, b = self.funcionario.pk, self.par.pk
        for campo, direccion, lista in [('cumplimiento_cargo', 'desc', [a, b]),
                                        ('cumplimiento_cargo', 'asc', [b, a]),
                                        ('total', 'desc', [a, b])]:
            with self.subTest(campo=campo, direccion=direccion):
                respuesta = self.detalle(orden=campo, direccion=direccion)
                self.assertEqual(respuesta.status_code, 200)
                controles = Controles(respuesta.content.decode())
                self.assertEqual(controles.seleccion['orden_ui'], [f'{campo}:{direccion}'])
                self.assertEqual(list(map(int, re.findall(r'data-persona="(\d+)"', respuesta.content.decode()))), lista)

    def test_distintivo_solo_para_inactiva(self):
        respuesta = self.grid()
        html = respuesta.content.decode()
        self.assertEqual(html.count('>Activa<'), 0)
        self.assertEqual(html.count('>Inactiva<'), 1)
        self.assertContains(respuesta, '<span class="resumen-estado">Inactiva</span>')

    def test_cargo_singular_y_filtro_interactivo(self):
        respuesta = self.detalle()
        self.assertContains(respuesta, '<span class="resumen-cargo-nombre">Cargo demo</span>')
        self.assertContains(respuesta, '<span class="resumen-cargo-dotacion">2 funcionarios activos</span>')
        self.par.is_active = False
        self.par.save(update_fields=['is_active'])
        respuesta = self.detalle()
        self.assertContains(respuesta, '<span class="resumen-cargo-dotacion">1 funcionario activo</span>')
        self.assertNotContains(respuesta, '1 funcionarios activos')
        self.assertContains(respuesta, '<button type="button" class="resumen-cargo" data-cargo-filtro="Cargo demo" aria-pressed="false">', count=1)
        self.assertNotContains(respuesta, 'Filtrar por Cargo demo')
        html = respuesta.content.decode()
        self.assertRegex(html, r'id="resumen-personas-titulo">Funcionarios activos</h2>\s*<button[^>]*data-cargo-limpiar hidden>Ver todos los cargos</button>\s*<div class="resumen-tabla"')
        # La tabla declara el cargo de cada fila para el filtro interactivo.
        self.assertContains(respuesta, '<span data-cargo="Cargo demo">')

    def test_ajuste_visible_solo_cuando_cambia_el_resultado(self):
        crear(self.delegado, {
            'tipo': 'felicitacion', 'fecha': date(2026, 10, 20), 'asunto': 'Felicitación',
            'descripcion': 'Detalle', 'procedencia': 'Vecino',
            'funcionario': str(self.funcionario.pk),
        }, imagen_png('respaldo.png'))
        respuesta = self.detalle()
        self.assertEqual(respuesta.status_code, 200)
        filas = re.findall(r'<tr data-persona="(\d+)">(.*?)</tr>', respuesta.content.decode(), re.S)
        datos = {int(pk): re.findall(r'<td>(.*?)</td>', fila, re.S) for pk, fila in filas}
        self.assertEqual(len(datos[self.funcionario.pk]), 9)
        self.assertTrue(datos[self.funcionario.pk][3].startswith('10%'))
        self.assertIn('Base 0% · +10 pts', datos[self.funcionario.pk][3])
        # Sin ajuste la celda queda en el porcentaje puro, sin subtexto.
        self.assertEqual(datos[self.par.pk][3], '0%')
        self.assertNotIn('Base', datos[self.par.pk][3])


class ContratosEstaticosTests(SimpleTestCase):
    def test_css_propio_usa_tokens_y_bordes_completos(self):
        css = (Path(__file__).parent.parent / 'static/agenda/coordinator_resumenes.css').read_text()
        for regla in ('border: 1px solid var(--line)', 'border-color: var(--accent)',
                      ':focus-visible', 'prefers-reduced-motion: reduce', 'transition: none',
                      'var(--surface)', 'var(--ink)', 'var(--muted)', 'var(--soft)',
                      '::backdrop', 'rgb(0 0 0 / 55%)'):
            self.assertIn(regla, css)
        for obsoleto in ('gradient(', 'opacity:', 'transform:'):
            self.assertNotIn(obsoleto, css)

    def test_js_propio_conecta_reactivos_dialogo_y_filtro(self):
        js = (Path(__file__).parent.parent / 'static/agenda/coordinator_resumenes.js').read_text()
        for fragmento in ('data-resumenes-reactivo', 'requestSubmit', 'showModal',
                          'data-metodologia-abrir', 'data-metodologia-cerrar',
                          'data-cargo-filtro', 'data-cargo-limpiar', 'tr[data-persona]',
                          "querySelector('[data-cargo]')", 'aria-pressed'):
            self.assertIn(fragmento, js)
