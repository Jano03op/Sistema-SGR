"""Contrato público del panel de decisiones de puntaje en El Tubo (S1–S2)."""
import re
from datetime import date, datetime, time, timedelta
from pathlib import Path
from unittest.mock import patch

from django.db import connection
from django.test import override_settings
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

from actividades.models import Actividad, CorreccionActividad, Evidencia, Solicitud
from actividades.tests.base import BaseActividades, HOY, crear_usuario
from cuentas.validadores import Rol
from indicadores.models import Periodo


def instante(dias):
    return timezone.make_aware(datetime.combine(HOY - timedelta(days=dias), time(12)))


@override_settings(PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])
class TuboDecisionesPuntajeTests(BaseActividades):
    def setUp(self):
        self.enterContext(patch('django.utils.timezone.localdate', return_value=HOY))
        self.otro_funcionario = crear_usuario(
            'otro.decisiones@example.test', Rol.FUNCIONARIO, self.delegacion, self.cargo)
        self.funcionario_otro_cargo = crear_usuario(
            'otrocargo.decisiones@example.test', Rol.FUNCIONARIO,
            self.delegacion, self.otro_cargo)
        self.ajeno = crear_usuario(
            'ajeno.decisiones@example.test', Rol.FUNCIONARIO,
            self.otra_delegacion, self.cargo)

    def abrir(self, usuario=None, **params):
        self.client.force_login(usuario or self.delegado)
        return self.client.get(reverse('agenda:tubo'), params)

    def solicitud(self, **datos):
        base = dict(
            funcionario=self.funcionario, creador=self.delegado, item=self.item,
            descripcion='Compromiso de decisión', contacto='Contacto ficticio',
            telefono='+56911111111', estado=Solicitud.Estado.REALIZADO,
            fecha_limite=HOY, actividad=None,
        )
        base.update(datos)
        return Solicitud.objects.create(**base)

    def con_evidencia(self, actividad, estado=Evidencia.Estado.APROBADA, validada=None):
        evidencia = self.crear_evidencia(actividad)
        Evidencia.objects.filter(pk=evidencia.pk).update(
            estado=estado, validada_en=validada)
        return actividad

    def correccion(self, actividad, estado='solicitada', solicitada_en=None):
        fila = CorreccionActividad.objects.create(
            actividad=actividad, actor=self.delegado, motivo='Corregir',
            foto_original='original.png')
        cambios = {'estado': estado}
        if solicitada_en is not None:
            cambios['solicitada_en'] = solicitada_en
        CorreccionActividad.objects.filter(pk=fila.pk).update(**cambios)
        return fila

    def actividad_aprobada(self, **datos):
        base = dict(puntuar=True, tipo_confirmado='ejecucion',
                    beneficiario_confirmado='otro')
        base.update(datos)
        return self.crear_actividad(**base)

    def decisiones(self, respuesta):
        datos = respuesta.context['seguimiento']['decisiones_puntaje']
        return {categoria['clave']: categoria['total']
                for categoria in datos['categorias']}

    def etiquetas(self, respuesta):
        return {categoria['clave']: categoria['etiqueta']
                for categoria in respuesta.context['seguimiento']['decisiones_puntaje']['categorias']}

    def escenario_mixto(self):
        aprobado = self.actividad_aprobada()
        rechazado = self.con_evidencia(self.crear_actividad(puntuar=False))
        por_decidir = self.crear_actividad()
        historico = self.con_evidencia(
            self.crear_actividad(puntuar=True), validada=instante(3))
        corregida_solicitada = self.actividad_aprobada()
        self.correccion(corregida_solicitada, estado='solicitada',
                        solicitada_en=instante(5))
        corregida_enviada = self.crear_actividad(puntuar=False)
        self.correccion(corregida_enviada, estado='enviada',
                        solicitada_en=instante(4))
        corregida_historica = self.con_evidencia(
            self.crear_actividad(puntuar=True), validada=instante(6))
        self.correccion(corregida_historica, estado='solicitada',
                        solicitada_en=instante(2))
        for actividad in (aprobado, rechazado, por_decidir, historico,
                          corregida_solicitada, corregida_enviada, corregida_historica):
            self.solicitud(actividad=actividad, fecha_limite=HOY)
        # Pendientes y no realizados quedan fuera del panel de decisiones.
        for estado in (Solicitud.Estado.INGRESADO, Solicitud.Estado.PENDIENTE,
                       Solicitud.Estado.EN_PROCESO, Solicitud.Estado.POR_VERIFICAR,
                       Solicitud.Estado.RETIRADO):
            self.solicitud(estado=estado, actividad=None, fecha_limite=HOY)
        return {'aprobado': 1, 'rechazado': 1, 'por_decidir': 2, 'a_corregir': 3,
                'total': 7}

    def test_clasifica_solo_realizados_por_puntaje_con_precedencia_de_correccion(self):
        esperadas = self.escenario_mixto()
        for usuario in (self.funcionario, self.delegado, self.coordinador, self.administrador):
            with self.subTest(rol=usuario.rol):
                respuesta = self.abrir(usuario=usuario, periodo=self.periodo.pk)
                self.assertEqual(respuesta.status_code, 200)
                datos = respuesta.context['seguimiento']['decisiones_puntaje']
                self.assertEqual(self.decisiones(respuesta), {
                    'aprobado': esperadas['aprobado'],
                    'rechazado': esperadas['rechazado'],
                    'por_decidir': esperadas['por_decidir'],
                    'a_corregir': esperadas['a_corregir'],
                })
                self.assertEqual(datos['total'], esperadas['total'])
                self.assertEqual([c['clave'] for c in datos['categorias']],
                                 ['aprobado', 'rechazado', 'por_decidir', 'a_corregir'])
                self.assertEqual(self.etiquetas(respuesta), {
                    'aprobado': 'Aprobados con puntos',
                    'rechazado': 'Rechazados sin puntos',
                    'por_decidir': 'Por decidir',
                    'a_corregir': 'A corregir',
                })

    def test_la_evidencia_no_sustituye_a_la_decision_de_puntaje(self):
        # Sin foto: el puntaje explícito confirmado ya es «Aprobados con puntos».
        aprobado_sin_foto = self.actividad_aprobada()
        # Con foto aprobada: un rechazo explícito sigue siendo «Rechazados sin puntos».
        rechazado_con_foto = self.con_evidencia(self.crear_actividad(puntuar=False))
        # «Por decidir» incluye el sí histórico sin confirmación requerida.
        historico = self.con_evidencia(self.crear_actividad(puntuar=True))
        sin_puntaje = self.con_evidencia(self.crear_actividad(), estado=Evidencia.Estado.PENDIENTE)
        for actividad in (aprobado_sin_foto, rechazado_con_foto, historico, sin_puntaje):
            self.solicitud(actividad=actividad, fecha_limite=HOY)
        respuesta = self.abrir(periodo=self.periodo.pk)
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(self.decisiones(respuesta),
                         {'aprobado': 1, 'rechazado': 1, 'por_decidir': 2, 'a_corregir': 0})
        self.assertEqual(respuesta.context['seguimiento']['decisiones_puntaje']['total'], 4)

    def test_periodo_filtros_y_fechas_acotan_el_panel_sin_tocar_el_listado(self):
        self.solicitud(actividad=self.actividad_aprobada(), fecha_limite=HOY)
        self.solicitud(actividad=self.crear_actividad(puntuar=False),
                       funcionario=self.otro_funcionario, fecha_limite=HOY)
        self.solicitud(actividad=self.crear_actividad(puntuar=False),
                       fecha_limite=HOY + timedelta(days=5))
        self.solicitud(actividad=self.actividad_aprobada(
                           funcionario=self.funcionario_otro_cargo,
                           item=self.item_otro_cargo),
                       funcionario=self.funcionario_otro_cargo,
                       item=self.item_otro_cargo, fecha_limite=HOY)
        self.solicitud(actividad=self.actividad_aprobada(), fecha_limite=date(2026, 9, 20))
        self.solicitud(estado=Solicitud.Estado.PENDIENTE, actividad=None, fecha_limite=HOY)
        pasado = Periodo.objects.create(
            nombre='Período anterior', fecha_inicio=date(2026, 7, 1),
            fecha_fin=date(2026, 9, 30), abierto=False)
        # El listado del Tubo conserva su alcance independiente del período.
        base = self.abrir(periodo=self.periodo.pk)
        self.assertEqual(base.context['seguimiento']['total'], 6)
        # Decisiones: solo realizados con plazo en el período seleccionado.
        self.assertEqual(self.decisiones(base),
                         {'aprobado': 2, 'rechazado': 2, 'por_decidir': 0, 'a_corregir': 0})
        self.assertEqual(base.context['seguimiento']['decisiones_puntaje']['total'], 4)

        por_cargo = self.abrir(periodo=self.periodo.pk, cargo=self.cargo.pk)
        self.assertEqual(self.decisiones(por_cargo),
                         {'aprobado': 1, 'rechazado': 2, 'por_decidir': 0, 'a_corregir': 0})
        por_responsable = self.abrir(
            periodo=self.periodo.pk, solicitud_funcionario=self.funcionario.pk)
        self.assertEqual(self.decisiones(por_responsable),
                         {'aprobado': 1, 'rechazado': 1, 'por_decidir': 0, 'a_corregir': 0})
        por_cargo_y_responsable = self.abrir(
            periodo=self.periodo.pk, cargo=self.cargo.pk,
            solicitud_funcionario=self.funcionario.pk)
        self.assertEqual(self.decisiones(por_cargo_y_responsable),
                         {'aprobado': 1, 'rechazado': 1, 'por_decidir': 0, 'a_corregir': 0})
        por_fechas = self.abrir(
            periodo=self.periodo.pk, cargo=self.cargo.pk,
            solicitud_desde=HOY.isoformat(), solicitud_hasta=HOY.isoformat())
        self.assertEqual(self.decisiones(por_fechas),
                         {'aprobado': 1, 'rechazado': 1, 'por_decidir': 0, 'a_corregir': 0})
        anterior = self.abrir(periodo=pasado.pk)
        self.assertEqual(anterior.context['seguimiento']['decisiones_puntaje']['total'], 1)
        self.assertEqual(self.decisiones(anterior)['aprobado'], 1)
        # Filtros de estado y urgencia que excluyen realizados dejan el panel en cero.
        for parametros in ({'solicitud_estado': 'ingresado'},
                           {'solicitud_urgencia': 'abiertas'}):
            with self.subTest(filtros=parametros):
                vacia = self.abrir(periodo=self.periodo.pk, **parametros)
                self.assertEqual(self.decisiones(vacia),
                                 {'aprobado': 0, 'rechazado': 0, 'por_decidir': 0, 'a_corregir': 0})
                self.assertEqual(
                    vacia.context['seguimiento']['decisiones_puntaje']['total'], 0)
        # El panel renderizado refleja el total filtrado.
        panel = por_cargo.content.decode().split('class="tubo-decisiones"', 1)[1]
        panel = panel.split('</section>', 1)[0]
        self.assertIn('<strong class="tubo-decisiones-total-cifra">3</strong>', panel)

    def test_alcance_por_rol_y_sin_fuga_entre_delegaciones(self):
        self.solicitud(actividad=self.actividad_aprobada(), fecha_limite=HOY)
        actividad_b = self.crear_actividad(
            funcionario=self.ajeno, item=self.item_otra_delegacion, puntuar=False)
        self.solicitud(actividad=actividad_b, funcionario=self.ajeno,
                       item=self.item_otra_delegacion, fecha_limite=HOY)
        esperados = [
            (self.funcionario, {'aprobado': 1, 'rechazado': 0, 'por_decidir': 0, 'a_corregir': 0}),
            (self.delegado, {'aprobado': 1, 'rechazado': 0, 'por_decidir': 0, 'a_corregir': 0}),
            (self.ajeno, {'aprobado': 0, 'rechazado': 1, 'por_decidir': 0, 'a_corregir': 0}),
            (self.delegado_ajeno, {'aprobado': 0, 'rechazado': 1, 'por_decidir': 0, 'a_corregir': 0}),
            (self.coordinador, {'aprobado': 1, 'rechazado': 1, 'por_decidir': 0, 'a_corregir': 0}),
            (self.administrador, {'aprobado': 1, 'rechazado': 1, 'por_decidir': 0, 'a_corregir': 0}),
        ]
        for usuario, conteos in esperados:
            with self.subTest(rol=usuario.rol, usuario=usuario.email):
                respuesta = self.abrir(usuario=usuario, periodo=self.periodo.pk)
                self.assertEqual(respuesta.status_code, 200)
                self.assertEqual(self.decisiones(respuesta), conteos)
                self.assertEqual(
                    respuesta.context['seguimiento']['decisiones_puntaje']['total'],
                    sum(conteos.values()))

    def test_dashboard_delegado_conserva_salida_analitica_y_comparte_clasificacion(self):
        esperadas = self.escenario_mixto()
        self.client.force_login(self.delegado)
        dashboard = self.client.get(reverse('agenda:dashboard_analitico'), {
            'vista': 'agenda', 'periodo': self.periodo.pk})
        self.assertEqual(dashboard.status_code, 200)
        decisiones = dashboard.context['agenda']['tendencias']['decisiones']
        self.assertEqual(
            [(segmento['etiqueta'], segmento['valor']) for segmento in decisiones['segmentos']],
            [('Aprobado', 1), ('A corregir', 3), ('Rechazado', 1), ('Por decidir', 2)])
        self.assertEqual(decisiones['total'], 7)
        self.assertEqual(decisiones['subtitulo'], 'Realizados del período por fecha límite.')
        self.assertEqual(
            decisiones['nota'],
            'La evidencia aprobada no es una decisión: solo el puntaje explícito cuenta.')
        self.assertEqual(
            decisiones['accesible'],
            'Decisión sobre los realizados: Aprobado 1; A corregir 3; '
            'Rechazado 1; Por decidir 2; total 7')
        self.assertEqual(set(decisiones['espera']),
                         {'mediana', 'maximo', 'desconocidos', 'pendientes'})
        tubo = self.abrir(periodo=self.periodo.pk)
        self.assertEqual(self.decisiones(tubo), {
            'aprobado': esperadas['aprobado'],
            'rechazado': esperadas['rechazado'],
            'por_decidir': esperadas['por_decidir'],
            'a_corregir': esperadas['a_corregir'],
        })

    def test_panel_accesible_cuatro_categorias_total_y_ceros_neutros(self):
        self.escenario_mixto()
        respuesta = self.abrir(periodo=self.periodo.pk)
        html = respuesta.content.decode()
        self.assertIn('agenda/tubo_decisiones.css', html)
        panel = html.split('class="tubo-decisiones"', 1)[1].split('</section>', 1)[0]
        self.assertIn('id="tubo-decisiones-titulo"', panel)
        self.assertIn('Decisión de puntaje de compromisos realizados', panel)
        self.assertIn(
            '<p class="tubo-decisiones-total">Total de realizados: '
            '<strong class="tubo-decisiones-total-cifra">7</strong></p>', panel)
        esperadas = [
            ('aprobado', 'Aprobados con puntos', 1),
            ('rechazado', 'Rechazados sin puntos', 1),
            ('por_decidir', 'Por decidir', 2),
            ('a_corregir', 'A corregir', 3),
        ]
        for clave, etiqueta, total in esperadas:
            bloque = re.search(
                rf'<li class="[^"]*tubo-decision-{clave}[^"]*"[^>]*>(.*?)</li>',
                panel, re.S)
            self.assertIsNotNone(bloque, clave)
            self.assertIn(
                f'<span class="tubo-decision-etiqueta">{etiqueta}</span>',
                bloque.group(1))
            self.assertIn(
                f'<strong class="tubo-decision-cifra">{total}</strong>',
                bloque.group(1))
        self.assertIn('aria-label="Conteo por decisión de puntaje"', panel)
        for vocablo in ('Aprobados', 'Rechazados', 'Por decidir', 'A corregir'):
            self.assertIn(vocablo, panel)

        futuro = Periodo.objects.create(
            nombre='Sin decisiones', fecha_inicio=date(2027, 1, 1),
            fecha_fin=date(2027, 3, 31), abierto=False)
        vacia = self.abrir(periodo=futuro.pk).content.decode()
        panel_vacio = vacia.split('class="tubo-decisiones"', 1)[1].split('</section>', 1)[0]
        self.assertEqual(panel_vacio.count('tubo-decision-cero'), 4)
        self.assertEqual(panel_vacio.count('<strong class="tubo-decision-cifra">0</strong>'), 4)
        self.assertIn('<strong class="tubo-decisiones-total-cifra">0</strong>', panel_vacio)
        css = Path('agenda/static/agenda/tubo_decisiones.css').read_text(encoding='utf-8')
        for token in ('var(--ok)', 'var(--warn)', 'var(--bad)', 'var(--muted)',
                      'var(--surface)', 'var(--line)'):
            self.assertIn(token, css)
        self.assertIn('.tubo-decision-cero', css)

    def test_panel_solo_aparece_en_la_seccion_tubo(self):
        self.escenario_mixto()
        for usuario, seccion in ((self.delegado, 'realizadas'),
                                 (self.funcionario, 'mis')):
            with self.subTest(usuario=usuario.rol, seccion=seccion):
                respuesta = self.abrir(usuario=usuario, seccion=seccion,
                                       periodo=self.periodo.pk)
                self.assertEqual(respuesta.status_code, 200)
                self.assertNotIn('tubo-decisiones', respuesta.content.decode())
                self.assertNotIn('decisiones_puntaje', respuesta.context.get('seguimiento', {}))

    def test_lectura_sin_escrituras_en_todos_los_roles_y_filtros(self):
        self.escenario_mixto()
        modelos = (Solicitud, Actividad, Evidencia, CorreccionActividad)
        antes = {modelo.__name__: list(modelo.objects.order_by('pk').values())
                 for modelo in modelos}
        for usuario in (self.funcionario, self.delegado, self.coordinador, self.administrador):
            for parametros in ({'periodo': self.periodo.pk},
                               {'periodo': self.periodo.pk, 'cargo': self.cargo.pk},
                               {'periodo': self.periodo.pk, 'solicitud_urgencia': 'realizado'}):
                with self.subTest(rol=usuario.rol, filtros=parametros):
                    self.assertEqual(self.abrir(usuario=usuario, **parametros).status_code, 200)
        despues = {modelo.__name__: list(modelo.objects.order_by('pk').values())
                   for modelo in modelos}
        self.assertEqual(antes, despues)

    def test_consultas_de_decisiones_no_crecen_por_filas(self):
        self.solicitud(actividad=self.actividad_aprobada(), fecha_limite=HOY)
        self.client.force_login(self.delegado)
        with CaptureQueriesContext(connection) as inicial:
            respuesta = self.client.get(
                reverse('agenda:tubo'), {'periodo': self.periodo.pk})
        self.assertEqual(respuesta.status_code, 200)
        for indice in range(6):
            actividad = self.actividad_aprobada() if indice % 2 else self.crear_actividad(
                puntuar=False)
            if indice == 2:
                self.correccion(actividad, estado='solicitada', solicitada_en=instante(1))
            self.solicitud(actividad=actividad, fecha_limite=HOY,
                           descripcion=f'Compromiso adicional {indice}')
        with CaptureQueriesContext(connection) as ampliado:
            respuesta = self.client.get(
                reverse('agenda:tubo'), {'periodo': self.periodo.pk})
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(
            respuesta.context['seguimiento']['decisiones_puntaje']['total'], 7)
        self.assertEqual(len(inicial), len(ampliado))
