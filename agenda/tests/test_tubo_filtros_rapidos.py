"""Tarjetas como filtros rápidos y toolbar en una fila del Tubo (S1–S2, S5)."""
import re
from datetime import timedelta
from html import unescape
from unittest.mock import patch

from django.urls import reverse

from actividades.models import Solicitud
from actividades.tests.base import BaseActividades, HOY


class TuboFiltrosRapidosTests(BaseActividades):
    def setUp(self):
        self.enterContext(patch('django.utils.timezone.localdate', return_value=HOY))
        self.solicitud(-3, descripcion='Reparación vencida')
        self.cercana = self.solicitud(2, descripcion='Poda por vencer')
        self.lejana = self.solicitud(20, descripcion='Cerco en plazo')
        self.solicitud(1, descripcion='Taller realizado', estado='realizado',
                       actividad=self.crear_actividad())

    def solicitud(self, dias, **cambios):
        datos = dict(funcionario=self.funcionario, creador=self.funcionario, item=self.item,
                     fecha_limite=HOY + timedelta(days=dias))
        datos.update(cambios)
        return Solicitud.objects.create(**datos)

    def tubo(self, usuario=None, **params):
        self.client.force_login(usuario or self.delegado)
        return self.client.get(reverse('agenda:tubo'), params)

    def tarjetas(self, respuesta):
        return respuesta.content.decode().split('tubo-tarjetas', 1)[1].split('</section>', 1)[0]

    def enlaces(self, seccion_html):
        return [unescape(enlace) for enlace in re.findall(r'href="([^"]+)"', seccion_html)]

    def tarjetas_por_etiqueta(self, seccion_html, etiqueta):
        return [bloque for bloque in seccion_html.split('<a ')[1:]
                if f'>{etiqueta}</span>' in bloque.split('</a>', 1)[0]]

    def test_la_tarjeta_en_seguimiento_cuenta_solo_compromisos_abiertos(self):
        """S1: «En seguimiento» ya no suma las realizadas; el total real sigue en la mesa."""
        respuesta = self.tubo()
        seguimiento = respuesta.context['seguimiento']
        self.assertEqual(seguimiento['total'], 4)
        self.assertEqual(seguimiento['abiertas'], 3)
        tarjeta = self.tarjetas(respuesta).split('<a ', 1)[1].split('</a>', 1)[0]
        self.assertIn('<strong>3</strong>', tarjeta)
        self.assertIn('Sin filtros', tarjeta)

    def test_las_tarjetas_son_anclas_que_alternan_la_urgencia(self):
        """S1: cada tarjeta es un enlace GET real; alterna la urgencia sin abrir ficha."""
        respuesta = self.tubo(solicitud_busqueda='poda', solicitud_estado='ingresado',
                              solicitud_territorio='norte', solicitud_pagina='2')
        tarjetas = self.tarjetas(respuesta)
        enlaces = self.enlaces(tarjetas)
        self.assertEqual(len(enlaces), 4)
        for enlace in enlaces:
            self.assertIn('solicitud_busqueda=poda', enlace)
            self.assertIn('solicitud_estado=ingresado', enlace)
            self.assertIn('solicitud_territorio=norte', enlace)
            self.assertNotIn('solicitud_pagina', enlace)
        self.assertIn('solicitud_urgencia=abiertas', enlaces[0])
        self.assertIn('solicitud_urgencia=vencida', enlaces[1])
        self.assertIn('solicitud_urgencia=por_vencer', enlaces[2])
        self.assertIn('solicitud_urgencia=realizado', enlaces[3])
        # Eje exclusivo: sin urgencia activa, ninguna tarjeta se marca como actual.
        self.assertNotIn('aria-current', tarjetas)

    def test_la_tarjeta_activa_se_desactiva_al_clic_otra_vez(self):
        """S1: la tarjeta activa enlaza sin urgencia (quita el filtro) y conserva lo demás."""
        respuesta = self.tubo(solicitud_urgencia='vencida', solicitud_busqueda='poda')
        tarjetas = self.tarjetas(respuesta)
        self.assertEqual(tarjetas.count('aria-current="true"'), 1)
        enlaces = self.enlaces(tarjetas)
        self.assertNotIn('solicitud_urgencia', enlaces[1])
        self.assertIn('solicitud_busqueda=poda', enlaces[1])
        activas = self.tarjetas_por_etiqueta(tarjetas, 'Vencidas')
        self.assertEqual(len(activas), 1)
        self.assertIn('aria-current="true"', activas[0].split('>', 1)[0])
        # Las demás siguen proponiendo su urgencia en el mismo eje.
        self.assertIn('solicitud_urgencia=abiertas', enlaces[0])
        self.assertIn('solicitud_urgencia=por_vencer', enlaces[2])
        self.assertIn('solicitud_urgencia=realizado', enlaces[3])

    def test_urgencia_abiertas_filtra_solo_no_realizadas_en_todos_los_roles(self):
        """S1: «Solo compromisos abiertos» opera en el mismo GET para todo el alcance."""
        for usuario in (self.funcionario, self.delegado, self.coordinador, self.administrador):
            with self.subTest(rol=usuario.rol):
                respuesta = self.tubo(usuario, solicitud_urgencia='abiertas')
                self.assertEqual(respuesta.status_code, 200)
                self.assertEqual(respuesta.context['seguimiento']['pagina'].paginator.count, 3)
                self.assertNotContains(respuesta, 'Taller realizado')
                self.assertContains(respuesta, '<option value="abiertas" selected>')

    def test_urgencias_existentes_siguen_filtrando(self):
        for urgencia, esperadas in [('vencida', {'Reparación vencida'}),
                                    ('por_vencer', {'Poda por vencer'}),
                                    ('en_plazo', {'Cerco en plazo'}),
                                    ('realizado', {'Taller realizado'})]:
            with self.subTest(urgencia=urgencia):
                respuesta = self.tubo(solicitud_urgencia=urgencia)
                self.assertEqual(respuesta.context['seguimiento']['pagina'].paginator.count, 1)
                self.assertIn(respuesta.context['seguimiento']['pagina'][0].descripcion, esperadas)

    def test_urgencia_invalida_sigue_rechazada(self):
        self.assertEqual(self.tubo(solicitud_urgencia='rojo').status_code, 400)

    def test_el_contador_de_filtros_secundarios_cuenta_rango_y_controles(self):
        """S2: el rango de fechas cuenta una vez; cada control autorizado, una vez."""
        respuesta = self.tubo(solicitud_desde=HOY.isoformat(), solicitud_hasta=HOY.isoformat(),
                              solicitud_origen='interna_municipal', cargo=self.cargo.pk)
        self.assertEqual(respuesta.context['seguimiento']['secundarios'], 3)
        self.assertContains(respuesta, 'Más filtros · 3 activos')
        self.assertContains(respuesta, '<details class="tubo-avanzados">')
        self.assertContains(respuesta, '>Limpiar</a>')
        self.assertEqual(self.tubo(solicitud_desde=HOY.isoformat()).context['seguimiento']['secundarios'], 1)
        self.assertEqual(self.tubo().context['seguimiento']['secundarios'], 0)
        self.assertEqual(self.tubo(solicitud_busqueda='poda').context['seguimiento']['secundarios'], 0)

    def test_el_responsable_cuenta_como_secundario_autorizado(self):
        respuesta = self.tubo(solicitud_funcionario=self.funcionario.pk)
        self.assertEqual(respuesta.context['seguimiento']['secundarios'], 1)

    def test_toolbar_de_una_fila_con_mas_filtros_y_aplicar(self):
        """S2: búsqueda, estado y urgencia en la fila; el resto va dentro de «Más filtros»."""
        respuesta = self.tubo()
        html = respuesta.content.decode()
        self.assertIn('class="btn tubo-primario"', html)
        self.assertNotIn('Los filtros se aplican a la sección activa.', html)
        self.assertIn('>Más filtros</summary>', html)
        self.assertIn('placeholder="Buscar solicitud..."', html)
        self.assertNotIn('>Limpiar</a>', html)
        self.assertNotIn('Territorio, origen, área y cargo compartido', html)
        for nombre in ('solicitud_busqueda', 'solicitud_estado', 'solicitud_urgencia',
                       'solicitud_desde', 'solicitud_hasta', 'solicitud_territorio',
                       'solicitud_origen', 'solicitud_area', 'name="cargo"',
                       'data-busqueda-dinamica'):
            self.assertIn(nombre, html)
