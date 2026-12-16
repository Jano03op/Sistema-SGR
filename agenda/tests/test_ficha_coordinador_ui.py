"""Contrato público de la ficha resumen del Coordinador (T2, S2–S6): fase RED.

La ruta ``GET /agenda/delegaciones/<delegacion>/funcionarios/<funcionario>/``
todavía no existe (T1), de modo que cada prueba sin parche observa un ``404``
frente al ``200`` exigido: ese es el RED. Los casos de semáforo y redondeo
parchean la salida del selector canónico ``agenda.ficha_coordinador.ficha``
solo dentro de la prueba y previa comprobación de que el módulo existe; sin
él se saltan, así que ningún resultado aparente proviene de un parche inexistente.
"""
import importlib
import re
from datetime import date
from decimal import Decimal
from unittest import mock

from django.test import override_settings
from django.urls import reverse

from actividades.tests.base import (BaseActividades, crear_asignacion, crear_usuario,
                                    imagen_png)
from agenda.cumplimiento import FilaCumplimiento, redondear
from cuentas.models import Ausencia
from cuentas.validadores import Rol
from indicadores.models import MetaItem
from organizacion.felicitaciones_reclamos import crear

from . import test_portal as pruebas_base

RUTA = '/agenda/delegaciones/{delegacion}/funcionarios/{funcionario}/'
RANGO = '01-10-2026 al 31-12-2026'


@override_settings(PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])
class FichaResumenBase(BaseActividades):
    """Escenario canónico: pauta, ausencia y felicitación; y personas vacías para contraste."""

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        MetaItem.objects.create(item=cls.item, periodo=cls.periodo, objetivo=4, peso=100)
        crear_asignacion(cls.funcionario, cls.item, objetivo=4)
        cls.sin_ajuste = crear_usuario('sin.ajuste@example.com', Rol.FUNCIONARIO,
                                       cls.delegacion, cls.cargo)
        crear_asignacion(cls.sin_ajuste, cls.item, objetivo=4)
        cls.par = crear_usuario('par@example.com', Rol.FUNCIONARIO, cls.delegacion, cls.cargo)
        cls.reclamado = crear_usuario('reclamado@example.com', Rol.FUNCIONARIO,
                                      cls.delegacion, cls.cargo)
        crear_asignacion(cls.reclamado, cls.item, objetivo=4)
        # 28 días corridos desde el lunes 05-10: 20 días hábiles dentro del período.
        Ausencia.objects.create(funcionario=cls.funcionario, motivo='licencia_medica',
                                fecha_inicio=date(2026, 10, 5), dias=28,
                                registrado_por=cls.delegado)
        crear(cls.delegado, {
            'tipo': 'felicitacion', 'fecha': date(2026, 10, 20), 'asunto': 'Atención ejemplar',
            'descripcion': 'Detalle', 'procedencia': 'Vecino',
            'funcionario': str(cls.funcionario.pk),
        }, imagen_png('respaldo.png'))
        crear(cls.delegado, {
            'tipo': 'reclamo', 'fecha': date(2026, 11, 10), 'asunto': 'Retraso en informe',
            'descripcion': 'Detalle', 'procedencia': 'Vecino',
            'funcionario': str(cls.reclamado.pk),
        })

    def setUp(self):
        """Una aprobada confirmada, una pendiente, una rechazada y una sin evidencia."""
        aprobada = self.crear_evidencia(self.crear_actividad(ingresa_agenda=True))
        aprobada.aprobar(self.delegado)
        pruebas_base.confirmar_puntaje(aprobada.actividad, self.delegado)
        self.crear_evidencia(self.crear_actividad(ingresa_agenda=True))
        self.crear_evidencia(self.crear_actividad(ingresa_agenda=True)).rechazar(
            self.delegado, 'Revisar')
        self.crear_actividad()

    def ficha(self, persona=None, **datos):
        self.client.force_login(self.coordinador)
        return self.client.get(RUTA.format(delegacion=self.delegacion.pk,
                                           funcionario=(persona or self.funcionario).pk),
                               datos)

    def html(self, respuesta):
        return respuesta.content.decode()

    def selector_parchado(self, salida):
        """Parchea la salida del selector canónico; salta si T1 aún no lo publica."""
        try:
            modulo = importlib.import_module('agenda.ficha_coordinador')
        except ImportError:
            self.skipTest('agenda.ficha_coordinador no existe todavía (T1)')
        if not hasattr(modulo, 'ficha'):
            self.skipTest('agenda.ficha_coordinador aún no expone el selector canónico ficha()')
        return mock.patch.object(modulo, 'ficha', return_value=salida)

    def salida_simulada(self, porcentaje):
        """Salida canónica del selector (contrato T1) con un resultado individual fijo."""
        resultado = Decimal(porcentaje)
        fila = FilaCumplimiento(self.item, 100, Decimal('2'), 1, resultado, resultado)
        return {
            'persona': self.funcionario, 'delegacion': self.delegacion,
            'periodo': self.periodo, 'periodos': [self.periodo],
            'filas_meta': [{'fila': fila, 'meta_base': Decimal('2'), 'ajustada': Decimal('2')}],
            'conteos': {'total': 1, 'aprobadas': 1, 'pendientes': 0,
                        'rechazadas': 0, 'sin_evidencia': 0},
            'reconocimiento': {'base': resultado, 'felicitaciones': 0, 'reclamos': 0,
                               'delta': Decimal('0'), 'sin_tope': resultado,
                               'puntaje': resultado, 'recortado': False},
            'cumplimiento_cargo': None, 'ausencias_periodo': [], 'dias_ausencia': 0,
            'ajuste_metas': False, 'registros_reconocimiento': [],
        }


class ContratoYNavegacionTests(FichaResumenBase):
    """S2 y payload: contrato del contexto, breadcrumb, sidebar y selector de período."""

    def test_contrato_canonico_del_contexto(self):
        respuesta = self.ficha()
        self.assertEqual(respuesta.status_code, 200)
        contexto = respuesta.context
        self.assertEqual(contexto['persona'].pk, self.funcionario.pk)
        self.assertEqual(contexto['delegacion'].pk, self.delegacion.pk)
        self.assertEqual(contexto['periodo'].pk, self.periodo.pk)
        self.assertIn(self.periodo, contexto['periodos'])
        self.assertIn('cumplimiento_cargo', contexto)  # opcional: puede venir en None
        self.assertIsInstance(contexto['filas_meta'], list)
        fila = contexto['filas_meta'][0]
        self.assertEqual(fila['fila'].item, self.item)
        self.assertEqual(fila['meta_base'], Decimal('4'))
        self.assertTrue(bool(fila['ajustada']))
        self.assertEqual(fila['fila'].meta, Decimal('3'))  # 4 ajustada por 20 hábiles ausentes
        self.assertEqual(fila['fila'].avance, 1)
        self.assertEqual(fila['fila'].falta, 2)
        self.assertEqual(redondear(fila['fila'].porcentaje), 33)
        self.assertEqual(contexto['conteos'],
                         {'total': 4, 'aprobadas': 1, 'pendientes': 1,
                          'rechazadas': 1, 'sin_evidencia': 1})
        self.assertEqual(contexto['ausencias_periodo'],
                         [{'tipo': 'licencia_medica', 'inicio': date(2026, 10, 5),
                           'fin': date(2026, 11, 1), 'dias_habiles': 20}])
        self.assertEqual(contexto['dias_ausencia'], 20)
        self.assertTrue(contexto['ajuste_metas'])
        self.assertEqual(len(contexto['registros_reconocimiento']), 1)
        registro = contexto['registros_reconocimiento'][0]
        self.assertEqual(registro['fecha'], date(2026, 10, 20))
        self.assertEqual(registro['get_tipo_display'], 'Felicitación')
        self.assertEqual(registro['asunto'], 'Atención ejemplar')

    def test_desde_la_delegacion_el_enlace_abre_la_ficha_del_periodo(self):
        self.client.force_login(self.coordinador)
        ruta = reverse('agenda:delegacion_detalle', args=[self.delegacion.pk])
        respuesta = self.client.get(ruta, {'periodo': self.periodo.pk})
        ficha = RUTA.format(delegacion=self.delegacion.pk, funcionario=self.funcionario.pk) + f'?periodo={self.periodo.pk}'
        self.assertContains(respuesta, f'href="{ficha}"')
        destino = self.client.get(ficha)
        self.assertEqual(destino.status_code, 200)
        self.assertTemplateUsed(destino, 'agenda/ficha_coordinador.html')
        self.assertEqual(destino.context['persona'], self.funcionario)
        self.assertEqual(destino.context['periodo'], self.periodo)

    def test_breadcrumb_sidebar_y_encabezado(self):
        respuesta = self.ficha()
        self.assertEqual(respuesta.status_code, 200)
        contenido = self.html(respuesta)
        self.assertContains(respuesta, f'<a class="volver" href="/agenda/delegaciones/?periodo={self.periodo.pk}">← Delegaciones</a>', html=True)
        self.assertContains(respuesta, f'<a href="/agenda/delegaciones/{self.delegacion.pk}/?periodo={self.periodo.pk}">{self.delegacion.nombre}</a>', html=True)
        activos = re.findall(r'<a[^>]*aria-current="page"[^>]*>', contenido)
        self.assertTrue(any('href="/agenda/delegaciones/"' in enlace for enlace in activos),
                        contenido)
        self.assertContains(respuesta, f'<h1 id="ficha-titulo">{self.funcionario.get_full_name()}</h1>', html=True)
        self.assertIn('Cargo demo', contenido)
        self.assertIn('Cumplimiento del cargo', contenido)

    def test_selector_periodo_y_formulario_con_periodo_preservado(self):
        respuesta = self.ficha(periodo=self.periodo.pk)
        self.assertEqual(respuesta.status_code, 200)
        contenido = self.html(respuesta)
        self.assertIn(RANGO, contenido)
        self.assertIn('<select name="periodo"', contenido)
        self.assertIn(f'value="{self.periodo.pk}" selected', contenido)
        self.assertRegex(contenido, r'<form[^>]*method="get"')


class ResumenSemaforoTests(FichaResumenBase):
    """S3: semáforo oficial 0–120 % y redondeo, sobre la salida canónica parcheada."""

    def test_semaforo_oficial_con_badge_extra_sobre_100(self):
        for porcentaje, nivel, extra in [(49, 'r', ''), (50, 'a', ''), (79, 'a', ''),
                                         (80, 'v', ''), (100, 'v', ''), (120, 'v', '+20% extra')]:
            with self.subTest(porcentaje=porcentaje):
                with self.selector_parchado(self.salida_simulada(porcentaje)):
                    respuesta = self.ficha()
                self.assertEqual(respuesta.status_code, 200)
                contenido = self.html(respuesta)
                self.assertIn(f'<span class="sem {nivel}">{porcentaje}%</span>', contenido)
                self.assertIn('Base de metas', contenido)
                if extra:
                    self.assertIn(extra, contenido)
                else:
                    self.assertNotIn('% extra', contenido)

    def test_porcentaje_redondeado_a_entero(self):
        with self.selector_parchado(self.salida_simulada(Decimal('49.6'))):
            respuesta = self.ficha()
        self.assertEqual(respuesta.status_code, 200)
        contenido = self.html(respuesta)
        self.assertIn('<span class="sem a">50%</span>', contenido)  # ROUND_HALF_UP: 49,6 → 50
        self.assertIn('aria-valuenow="50"', contenido)
        self.assertIn('<b>50%</b> · 1/2', contenido)
        self.assertNotIn('% extra', contenido)


class KpiOperativosTests(FichaResumenBase):
    """S3: grilla 2×2 de KPIs con total de actividades y En revisión neutro en cero."""

    def test_kpis_del_periodo_con_actividades(self):
        respuesta = self.ficha()
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta.context['conteos'],
                         {'total': 4, 'aprobadas': 1, 'pendientes': 1,
                          'rechazadas': 1, 'sin_evidencia': 1})
        contenido = self.html(respuesta)
        for etiqueta in ('Aprobadas', 'En revisión', 'Rechazadas', 'Sin evidencia'):
            self.assertIn(etiqueta, contenido)
        self.assertTrue(any(token in contenido
                            for token in ('ambar', 'num-warn', 'warn')),
                        'En revisión con >0 debe marcarse en ámbar')

    def test_kpi_en_revision_neutro_en_cero(self):
        respuesta = self.ficha(persona=self.par)
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta.context['conteos'],
                         {'total': 0, 'aprobadas': 0, 'pendientes': 0,
                          'rechazadas': 0, 'sin_evidencia': 0})
        contenido = self.html(respuesta)
        self.assertIn('En revisión', contenido)
        for token in ('ambar', 'num-warn', 'warn'):
            self.assertNotIn(token, contenido)


class ItemsYMetasTests(FichaResumenBase):
    """S4: tabla de pauta con prorrateo, filas sin ajuste y estado vacío."""

    def test_fila_con_meta_ajustada_por_ausencias(self):
        respuesta = self.ficha()
        self.assertEqual(respuesta.status_code, 200)
        fila = respuesta.context['filas_meta'][0]['fila']
        self.assertEqual(fila.avance, 1)
        self.assertEqual(fila.falta, 2)
        self.assertEqual(redondear(fila.porcentaje), 33)
        contenido = self.html(respuesta)
        self.assertIn('Visitas a terreno', contenido)
        self.assertIn('Base: 4 · ajustada', contenido)
        self.assertIn('<b>33%</b> · 1/3', contenido)

    def test_fila_sin_ajuste_muestra_meta_plana(self):
        respuesta = self.ficha(persona=self.sin_ajuste)
        self.assertEqual(respuesta.status_code, 200)
        datos = respuesta.context['filas_meta'][0]
        self.assertEqual(datos['meta_base'], Decimal('4'))
        self.assertEqual(datos['fila'].meta, Decimal('4'))
        contenido = self.html(respuesta)
        self.assertNotIn('Base: 4 · ajustada', contenido)
        self.assertIn('<b>0%</b> · 0/4', contenido)

    def test_metas_vacias_no_cuentan_como_cero(self):
        respuesta = self.ficha(persona=self.par)
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta.context['filas_meta'], [])
        self.assertIn('no cuenta como 0%', self.html(respuesta))


class AusenciasYReconocimientosTests(FichaResumenBase):
    """S5: ausencias con ajuste, desglose de felicitaciones y reclamos, y estados vacíos."""

    def test_ausencias_del_periodo_con_ajuste_proporcional(self):
        respuesta = self.ficha()
        self.assertEqual(respuesta.status_code, 200)
        contexto = respuesta.context
        self.assertEqual(contexto['dias_ausencia'], 20)
        self.assertEqual(contexto['ausencias_periodo'],
                         [{'tipo': 'licencia_medica', 'inicio': date(2026, 10, 5),
                           'fin': date(2026, 11, 1), 'dias_habiles': 20}])
        contenido = self.html(respuesta)
        self.assertIn('Ajuste proporcional aplicado', contenido)
        self.assertIn('Licencia médica', contenido)
        self.assertIn('05-10-2026 al 01-11-2026', contenido)
        self.assertNotIn('Sin ajuste en metas', contenido)

    def test_sin_ausencias_no_ajusta_metas(self):
        respuesta = self.ficha(persona=self.par)
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta.context['ausencias_periodo'], [])
        self.assertEqual(respuesta.context['dias_ausencia'], 0)
        self.assertFalse(respuesta.context['ajuste_metas'])
        contenido = self.html(respuesta)
        self.assertIn('Sin ajuste en metas', contenido)
        self.assertNotIn('Ajuste proporcional aplicado', contenido)

    def test_desglose_y_registros_de_reconocimiento(self):
        respuesta = self.ficha()
        self.assertEqual(respuesta.status_code, 200)
        reconocimiento = respuesta.context['reconocimiento']
        self.assertEqual(reconocimiento['felicitaciones'], 1)
        self.assertEqual(reconocimiento['reclamos'], 0)
        self.assertEqual(reconocimiento['delta'], Decimal('10'))
        self.assertEqual(redondear(reconocimiento['base']), 33)
        self.assertEqual(redondear(reconocimiento['puntaje']), 43)
        contenido = self.html(respuesta)
        for fragmento in ('Base propia', 'Felicitaciones (1 × +10 pts)',
                          'Reclamos (0 × -30 pts)', 'Resultado individual',
                          '+10 pts', '<span class="sem r">43%</span>',
                          '20-10-2026', 'Felicitación', 'Atención ejemplar',
                          'Gestionar felicitaciones y reclamos'):
            self.assertIn(fragmento, contenido)
        self.assertRegex(contenido,
                         rf'/organizacion/felicitaciones-reclamos/\?[^"\']*funcionario={self.funcionario.pk}\b')

    def test_reclamo_con_badge_negativo(self):
        respuesta = self.ficha(persona=self.reclamado)
        self.assertEqual(respuesta.status_code, 200)
        reconocimiento = respuesta.context['reconocimiento']
        self.assertEqual(reconocimiento['felicitaciones'], 0)
        self.assertEqual(reconocimiento['reclamos'], 1)
        self.assertEqual(reconocimiento['delta'], Decimal('-30'))
        self.assertEqual(reconocimiento['puntaje'], Decimal('0'))
        contenido = self.html(respuesta)
        for fragmento in ('Reclamos (1 × -30 pts)', '-30 pts',
                          '<span class="sem r">0%</span>',
                          '10-11-2026', 'Reclamo', 'Retraso en informe'):
            self.assertIn(fragmento, contenido)

    def test_reconocimiento_vacio_con_badge_neutro(self):
        respuesta = self.ficha(persona=self.par)
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta.context['registros_reconocimiento'], [])
        contenido = self.html(respuesta)
        for fragmento in ('Felicitaciones (0 × +10 pts)', 'Reclamos (0 × -30 pts)', '0 pts'):
            self.assertIn(fragmento, contenido)
