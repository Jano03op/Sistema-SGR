"""Contrato de la ficha compartida del funcionario (T2, S1–S5): fase RED.

La ficha del Delegado conserva su ruta pública histórica
(``GET /agenda/delegado/funcionario/<pk>/``) pero debe renderizar la misma
plantilla base ``agenda/ficha_funcionario_base.html`` que la Ficha resumen del
Coordinador (S5), adaptando solo el contexto del rol: breadcrumb «← Mi delegación»
(S1), barra de accesos ``.ficha-nav`` solo en la ficha del Delegado (S2) y el
mismo cuerpo de KPIs, pauta y reconocimientos (S3) con la piel propuesta
(``.ficha-kpi-num`` con ``num-ok``/``num-warn``/``num-bad`` en positivos,
``ficha-kpi-neutro`` en ceros y ``.ficha-num`` en las cuatro columnas numéricas).

Hoy el Delegado sirve ``agenda/funcionario_detalle.html`` (envoltorio sobre la
base compartida): la plantilla y la piel de T2 ya están publicadas, de modo que
las pruebas de piel del Coordinador pasan y las que exigen el contexto compartido
de T1 (``filas_meta``, KPIs del escenario, …) siguen en RED hasta que la vista del
Delegado publique ese contexto. Todo se
verifica sobre salida real de ambas rutas, sin parchear el selector canónico:
el escenario de ``FichaResumenBase`` ya produce conteos llenos y vacíos,
felicitación y reclamo. El chequeo de sidebar activa es de T3 (parent).
"""
import re

from django.urls import reverse

from .test_ficha_coordinador_ui import FichaResumenBase, RANGO

BASE_COMPARTIDA = 'agenda/ficha_funcionario_base.html'
KPIS = ('Aprobadas', 'En revisión', 'Rechazadas', 'Sin evidencia')
ACCESOS = ('Metas', 'Felicitaciones y reclamos', 'Actividades', 'Compromisos')
COLUMNAS_NUMERICAS = ('Ponderador', 'Meta', 'Avance validado', 'Falta')
ENCABEZADOS_DE_PAUTA = ('Ítem',) + COLUMNAS_NUMERICAS + ('Cumplimiento',)


def clases_de(atributos):
    """Tokens de la clase CSS dentro de una lista de atributos HTML."""
    if not atributos:
        return []
    coincidencia = re.search(r'class="([^"]*)"', atributos)
    return coincidencia.group(1).split() if coincidencia else []


class FichaCompartidaBase(FichaResumenBase):
    """Mismo escenario canónico de ``FichaResumenBase``, servido por ambas rutas."""

    def ficha_delegado(self, persona=None, **datos):
        self.client.force_login(self.delegado)
        ruta = reverse('agenda:funcionario_detalle', args=[(persona or self.funcionario).pk])
        return self.client.get(ruta, datos)

    def ficha_coordinador(self, persona=None, **datos):
        self.client.force_login(self.coordinador)
        ruta = reverse('agenda:ficha_coordinador',
                       args=[self.delegacion.pk, (persona or self.funcionario).pk])
        return self.client.get(ruta, datos)

    def kpis_del_periodo(self, contenido):
        """(valor, clases) de cada KPI operativo, indexado por su etiqueta visible."""
        kpis = {}
        for bloque in re.findall(r'<li[^>]*>(.*?)</li>', contenido, re.S):
            for etiqueta in KPIS:
                if re.search(rf'>\s*{re.escape(etiqueta)}\s*<', bloque):
                    dato = re.search(r'class="ficha-kpi-num([^"]*)"[^>]*>\s*(\d+)\s*<', bloque)
                    if dato:
                        kpis[etiqueta] = (dato.group(2), dato.group(1))
        return kpis

    def encabezados_de_la_tabla(self, contenido):
        """Tokens de clase de cada ``th`` de la tabla de ítems y metas, por etiqueta."""
        thead = re.search(r'<thead[^>]*>(.*?)</thead>', contenido, re.S)
        self.assertIsNotNone(thead, 'la tabla de ítems y metas debe tener thead')
        encabezados = {}
        for atributos, texto in re.findall(r'<th([^>]*)>(.*?)</th>', thead.group(1), re.S):
            encabezados[re.sub(r'<[^>]+>', '', texto).strip()] = clases_de(atributos)
        return encabezados

    def celdas_del_item(self, contenido, item):
        """Celdas ``(atributos, contenido)`` de la fila de la tabla para el ítem dado."""
        for fila in re.findall(r'<tr[^>]*>(.*?)</tr>', contenido, re.S):
            if item in fila and '<td' in fila:
                return re.findall(r'<td([^>]*)>(.*?)</td>', fila, re.S)
        self.fail(f'ninguna fila de la tabla muestra el ítem {item!r}')

    def valores_derechos_del_desglose(self, contenido):
        """Valor derecho de cada fila del desglose de reconocimientos, por etiqueta."""
        filas = {}
        for bloque in re.findall(r'<li[^>]*>(.*?)</li>', contenido, re.S):
            etiqueta = re.search(r'<span>([^<]+)</span>', bloque)
            valor = re.search(r'<b>([^<]*)</b>', bloque)
            if etiqueta and valor:
                filas[etiqueta.group(1).strip()] = valor.group(1).strip()
        return filas


class PlantillaCompartidaTests(FichaCompartidaBase):
    """S1 y S5: una sola plantilla base para ambos roles, con breadcrumb por rol."""

    def test_ambos_roles_renderizan_la_misma_plantilla_base(self):
        for obtener in (self.ficha_delegado, self.ficha_coordinador):
            with self.subTest(rol=obtener.__name__):
                respuesta = obtener()
                self.assertEqual(respuesta.status_code, 200)
                self.assertTemplateUsed(respuesta, BASE_COMPARTIDA)

    def test_breadcrumb_del_delegado_mantiene_mi_delegacion_y_periodo(self):
        respuesta = self.ficha_delegado()
        self.assertEqual(respuesta.status_code, 200)
        enlaces = re.findall(r'<a([^>]*)>\s*← Mi delegación\s*</a>', self.html(respuesta))
        self.assertTrue(enlaces, 'la ficha del Delegado debe volver con «← Mi delegación»')
        self.assertTrue(any(f'periodo={self.periodo.pk}' in atributos for atributos in enlaces),
                        'el breadcrumb del Delegado debe preservar el período activo')

    def test_las_fichas_comienzan_con_el_documento_html_sin_comentarios_visibles(self):
        for ficha in (self.ficha_delegado, self.ficha_coordinador):
            with self.subTest(rol=ficha.__name__):
                respuesta = ficha()
                self.assertTrue(respuesta.content.lstrip().startswith(b'<!DOCTYPE html>'))
                self.assertNotContains(respuesta, '{# Ficha')

    def test_el_menu_lateral_marca_el_destino_de_cada_rol(self):
        delegado = self.ficha_delegado().content.decode()
        coordinador = self.ficha_coordinador().content.decode()
        self.assertRegex(delegado, r'<a [^>]*title="Funcionarios" aria-current="page"')
        self.assertRegex(coordinador, r'<a [^>]*title="Delegaciones" aria-current="page"')

    def test_la_piel_compartida_alimenta_tambien_la_ficha_del_delegado(self):
        piel = set(re.findall(r'href="(/static/agenda/ficha[^"]*\.css[^"]*)"',
                              self.html(self.ficha_coordinador())))
        self.assertTrue(piel, 'la ficha del Coordinador debe enlazar su CSS de piel')
        del_delegado = self.html(self.ficha_delegado())
        for hoja in piel:
            with self.subTest(hoja=hoja):
                self.assertIn(hoja, del_delegado)


class AccesosYPeriodoTests(FichaCompartidaBase):
    """S2 y S5: accesos directos, selector de período recargable y cero Consultar."""

    def test_los_cuatro_accesos_directos_preservan_el_periodo(self):
        respuesta = self.ficha_delegado()
        self.assertEqual(respuesta.status_code, 200)
        contenido = self.html(respuesta)
        barra = re.search(r'<nav[^>]*ficha-nav[^>]*>(.*?)</nav>', contenido, re.S)
        self.assertIsNotNone(barra, 'la ficha del Delegado debe tener la barra .ficha-nav')
        enlaces = re.findall(r'href="([^"]+)"', barra.group(1))
        self.assertEqual(len(enlaces), 4,
                         f'la barra debe tener exactamente los 4 accesos: {enlaces}')
        for href in enlaces:
            with self.subTest(acceso=href):
                self.assertIn(f'funcionario={self.funcionario.pk}', href)
                self.assertIn(f'periodo={self.periodo.pk}', href)
        for etiqueta in ACCESOS:
            self.assertIn(etiqueta, barra.group(1), f'falta el acceso {etiqueta!r}')
        self.assertNotIn('card acts', contenido)  # sin la caja contenedora vieja

    def test_la_barra_de_accesos_solo_vive_en_la_ficha_del_delegado(self):
        del_delegado = self.html(self.ficha_delegado())
        self.assertIn('ficha-nav', del_delegado)
        del_coordinador = self.html(self.ficha_coordinador())
        self.assertNotIn('ficha-nav', del_coordinador)

    def test_selector_de_periodo_recargable_sin_tarjeta_ni_consultar(self):
        for obtener in (self.ficha_delegado, self.ficha_coordinador):
            with self.subTest(rol=obtener.__name__):
                respuesta = obtener(periodo=self.periodo.pk)
                self.assertEqual(respuesta.status_code, 200)
                contenido = self.html(respuesta)
                self.assertIn(RANGO, contenido)
                self.assertIn('<select name="periodo"', contenido)
                self.assertIn(f'value="{self.periodo.pk}" selected', contenido)
                self.assertRegex(contenido, r'<form[^>]*method="get"')
                self.assertNotIn('periodo-filtro', contenido)  # tarjeta extra eliminada
                self.assertNotIn('Consultar', contenido)  # botón viejo eliminado


class CuerpoCompartidoTests(FichaCompartidaBase):
    """S3: KPIs con color semántico solo en >0, alineación y unidades en puntos."""

    def test_kpis_positivos_con_clases_semanticas_en_ambos_roles(self):
        for obtener in (self.ficha_delegado, self.ficha_coordinador):
            with self.subTest(rol=obtener.__name__):
                respuesta = obtener()
                self.assertEqual(respuesta.status_code, 200)
                kpis = self.kpis_del_periodo(self.html(respuesta))
                self.assertEqual(set(kpis), set(KPIS), f'faltan KPIs: {set(KPIS) - set(kpis)}')
                esperados = {'Aprobadas': ('1', 'num-ok'), 'En revisión': ('1', 'num-warn'),
                             'Rechazadas': ('1', 'num-bad')}
                for etiqueta, (valor, modificador) in esperados.items():
                    with self.subTest(kpi=etiqueta):
                        self.assertEqual(kpis[etiqueta][0], valor)
                        self.assertIn(modificador, kpis[etiqueta][1].split())
                with self.subTest(kpi='Sin evidencia'):
                    self.assertEqual(kpis['Sin evidencia'][0], '1')
                    self.assertTrue(set(kpis['Sin evidencia'][1].split())
                                    & {'num-ok', 'num-warn', 'num-bad'},
                                    'con conteo >0 debe llevar color semántico')
                for etiqueta, (_, clases) in kpis.items():
                    self.assertNotIn('ficha-kpi-neutro', clases.split(),
                                     f'{etiqueta} >0 no debe ser neutro')

    def test_kpis_en_cero_son_neutros_en_ambos_roles(self):
        for obtener in (self.ficha_delegado, self.ficha_coordinador):
            with self.subTest(rol=obtener.__name__):
                respuesta = obtener(persona=self.par)
                self.assertEqual(respuesta.status_code, 200)
                kpis = self.kpis_del_periodo(self.html(respuesta))
                self.assertEqual(set(kpis), set(KPIS), f'faltan KPIs: {set(KPIS) - set(kpis)}')
                for etiqueta, (valor, clases) in kpis.items():
                    with self.subTest(kpi=etiqueta):
                        self.assertEqual(valor, '0')
                        tokens = clases.split()
                        self.assertIn('ficha-kpi-neutro', tokens)
                        self.assertFalse(set(tokens) & {'num-ok', 'num-warn', 'num-bad'},
                                         f'{etiqueta} en cero no debe llevar color semántico')

    def test_columnas_numericas_con_gancho_en_encabezado_y_celdas(self):
        for obtener in (self.ficha_delegado, self.ficha_coordinador):
            with self.subTest(rol=obtener.__name__):
                respuesta = obtener()
                self.assertEqual(respuesta.status_code, 200)
                contenido = self.html(respuesta)
                encabezados = self.encabezados_de_la_tabla(contenido)
                self.assertEqual(list(encabezados), list(ENCABEZADOS_DE_PAUTA),
                                 f'columnas de la pauta: {list(encabezados)}')
                for etiqueta in COLUMNAS_NUMERICAS:
                    self.assertIn('ficha-num', encabezados[etiqueta],
                                  f'el th de {etiqueta} debe llevar .ficha-num')
                for etiqueta in ('Ítem', 'Cumplimiento'):
                    self.assertNotIn('ficha-num', encabezados[etiqueta],
                                     f'{etiqueta} no es columna numérica')
                celdas = self.celdas_del_item(contenido, self.item.nombre)
                self.assertEqual(len(celdas), 5, f'la fila debe tener 5 celdas: {celdas}')
                for atributos, _ in celdas[:4]:
                    self.assertIn('ficha-num', clases_de(atributos))
                self.assertNotIn('ficha-num', clases_de(celdas[4][0]))

    def test_unidades_en_puntos_exactas_para_positivo_negativo_y_cero(self):
        casos = (
            (self.funcionario, 'Felicitaciones (1 × +10 pts)', '+10 pts'),
            (self.reclamado, 'Reclamos (1 × -30 pts)', '-30 pts'),
            (self.par, 'Felicitaciones (0 × +10 pts)', '0 pts'),
            (self.par, 'Reclamos (0 × -30 pts)', '0 pts'),
        )
        for obtener in (self.ficha_delegado, self.ficha_coordinador):
            for persona, etiqueta, unidad in casos:
                with self.subTest(rol=obtener.__name__, persona=persona.email, unidad=unidad):
                    respuesta = obtener(persona=persona)
                    self.assertEqual(respuesta.status_code, 200)
                    contenido = self.html(respuesta)
                    self.assertIn(etiqueta, contenido)
                    ajuste = re.search(r'Ajuste neto del período(.{0,200})', contenido, re.S)
                    self.assertIsNotNone(ajuste, 'debe mostrarse el ajuste neto del período')
                    self.assertIn(unidad, ajuste.group(1))

    def test_valores_derechos_de_reconocimiento_en_filas_distintas(self):
        """Cada fila del desglose muestra su propio total en puntos, no solo el neto."""
        casos = (
            (self.funcionario, ('Felicitaciones (1 × +10 pts)', '+10 pts'),
             ('Reclamos (0 × -30 pts)', '0 pts')),
            (self.reclamado, ('Felicitaciones (0 × +10 pts)', '0 pts'),
             ('Reclamos (1 × -30 pts)', '-30 pts')),
            (self.par, ('Felicitaciones (0 × +10 pts)', '0 pts'),
             ('Reclamos (0 × -30 pts)', '0 pts')),
        )
        for obtener in (self.ficha_delegado, self.ficha_coordinador):
            for persona, felicitaciones, reclamos in casos:
                with self.subTest(rol=obtener.__name__, persona=persona.email):
                    respuesta = obtener(persona=persona)
                    self.assertEqual(respuesta.status_code, 200)
                    valores = self.valores_derechos_del_desglose(self.html(respuesta))
                    self.assertEqual(valores.get(felicitaciones[0]), felicitaciones[1],
                                     f'la fila de felicitaciones debe mostrar {felicitaciones[1]!r}')
                    self.assertEqual(valores.get(reclamos[0]), reclamos[1],
                                     f'la fila de reclamos debe mostrar {reclamos[1]!r}')
                    self.assertNotEqual(felicitaciones[0], reclamos[0],
                                        'las dos filas deben ser entradas distintas')

    def test_enlace_de_gestion_preserva_el_periodo_en_la_ficha_del_delegado(self):
        respuesta = self.ficha_delegado()
        self.assertEqual(respuesta.status_code, 200)
        enlace = re.search(r'<a([^>]*)>\s*Gestionar felicitaciones y reclamos',
                           self.html(respuesta))
        self.assertIsNotNone(enlace,
                             'la ficha del Delegado debe enlazar a la gestión de reconocimientos')
        self.assertIn(f'funcionario={self.funcionario.pk}', enlace.group(1))
        self.assertIn(f'periodo={self.periodo.pk}', enlace.group(1))
