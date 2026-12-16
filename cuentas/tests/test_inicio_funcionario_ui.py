"""Regresiones públicas de la presentación del Inicio del Funcionario (T2, S1/S3/S4).

La página se lee como HTML renderizado en ``GET /cuentas/inicio/``: cabecera
única, cupo compartido compacto con puntos y tooltip nativo, botones de ingreso
habilitados o nativos deshabilitados, cuatro tarjetas de acción, franja de
progreso con el semáforo oficial 0–120 % y bandeja de pendientes prioritaria.
"""
from datetime import date, datetime, timedelta, timezone as dt_timezone
from html.parser import HTMLParser
from pathlib import Path
from unittest.mock import patch

from django.conf import settings
from django.test import override_settings
from django.urls import reverse

from actividades.cupos import CupoDiario
from actividades.models import Solicitud
from actividades.tests.base import HOY, BaseActividades, crear_asignacion
from cuentas.models import Ausencia


VACIOS = {'area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input', 'link',
          'meta', 'param', 'source', 'track', 'wbr'}


class Nodo:
    def __init__(self, tag, attrs):
        self.tag = tag
        self.attrs = attrs
        self.hijos = []
        self.textos = []

    def texto(self):
        partes = list(self.textos)
        for hijo in self.hijos:
            partes.append(hijo.texto())
        return ' '.join(' '.join(partes).split())

    def clases(self):
        return self.attrs.get('class', '').split()


class LectorHTML(HTMLParser):
    def __init__(self):
        super().__init__()
        self.raiz = Nodo('documento', {})
        self.pila = [self.raiz]

    def handle_starttag(self, tag, attrs):
        nodo = Nodo(tag, dict(attrs))
        self.pila[-1].hijos.append(nodo)
        if tag not in VACIOS:
            self.pila.append(nodo)

    def handle_startendtag(self, tag, attrs):
        self.pila[-1].hijos.append(Nodo(tag, dict(attrs)))

    def handle_endtag(self, tag):
        for indice in range(len(self.pila) - 1, 0, -1):
            if self.pila[indice].tag == tag:
                del self.pila[indice:]
                return

    def handle_data(self, data):
        self.pila[-1].textos.append(data)


def leer(html):
    lector = LectorHTML()
    lector.feed(html)
    return lector.raiz


def nodos(nodo, tag=None, clase=None):
    for hijo in nodo.hijos:
        if ((tag is None or hijo.tag == tag)
                and (clase is None or clase in hijo.clases())):
            yield hijo
        yield from nodos(hijo, tag=tag, clase=clase)


def buscar_controles(raiz, etiqueta):
    return [n for n in nodos(raiz) if n.tag in ('a', 'button') and n.texto() == etiqueta]


@override_settings(PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])
class InicioFuncionarioUiTests(BaseActividades):
    def setUp(self):
        self.enterContext(patch(
            'django.utils.timezone.now',
            return_value=datetime(2026, 10, 15, 15, tzinfo=dt_timezone.utc)))
        self.enterContext(patch('django.utils.timezone.localdate', return_value=HOY))
        self.client.force_login(self.funcionario)

    def inicio(self):
        respuesta = self.client.get(reverse('cuentas:inicio'))
        self.assertEqual(respuesta.status_code, 200)
        return respuesta

    def solicitud(self, dias=0, **cambios):
        datos = dict(
            funcionario=self.funcionario, creador=self.funcionario, item=self.item,
            descripcion='Compromiso (dato ficticio)', contacto='Vecino Demo',
            telefono='+56912345678', fecha_limite=HOY + timedelta(days=dias))
        datos.update(cambios)
        return Solicitud.objects.create(**datos)

    def rechazada(self, **cambios):
        evidencia = self.crear_evidencia(self.crear_actividad(**cambios))
        evidencia.rechazar(self.delegado, 'Foto borrosa')
        return evidencia

    def aprobada(self):
        actividad = self.crear_actividad()
        self.crear_evidencia(actividad).aprobar(self.delegado)
        actividad.revisar_puntaje(
            self.delegado, revision=actividad.revision_puntaje,
            tipo='ejecucion', beneficiario='otro', puntuar=True)

    def test_encabezado_unico_sin_duplicaciones_con_fecha_y_periodo(self):
        respuesta = self.inicio()
        raiz = leer(respuesta.content.decode())
        titulos = list(nodos(raiz, tag='h1'))
        self.assertEqual([titulo.texto() for titulo in titulos], ['Inicio'])
        self.assertContains(respuesta, 'inicio_funcionario.css')
        self.assertContains(respuesta, '15-10-2026')
        self.assertContains(respuesta, 'Trimestre demo')
        self.assertContains(respuesta, '01-10-2026')
        self.assertContains(respuesta, '31-12-2026')
        for obsoleto in ('Mi ficha personal', 'Semáforo de hoy', 'Límite diario:',
                         'Mis metas del trimestre', 'Te quedan', 'Te queda',
                         'Ver mi perfil completo'):
            with self.subTest(obsoleto=obsoleto):
                self.assertNotContains(respuesta, obsoleto)
        self.assertNotContains(respuesta, '<table')

    def test_cupo_compacto_con_puntos_canonicos_y_tooltip_nativo(self):
        self.crear_actividad()  # un registro de hoy computado por el servicio canónico
        respuesta = self.inicio()
        self.assertContains(respuesta, '6 de 7 disponibles hoy')
        raiz = leer(respuesta.content.decode())
        puntos = list(nodos(raiz, clase='inicio-f-punto'))
        self.assertEqual(len(puntos), 7)
        usados = [p for p in puntos if 'inicio-f-punto-usado' in p.clases()]
        self.assertEqual(len(usados), 1)
        detalles = list(nodos(raiz, tag='details', clase='inicio-f-info'))
        self.assertEqual(len(detalles), 1)
        resumen = list(nodos(detalles[0], tag='summary'))
        self.assertEqual([n.texto() for n in resumen], ['i'])
        self.assertContains(
            respuesta,
            'Límite diario compartido entre actividades y compromisos de El Tubo')
        self.assertFalse(CupoDiario.objects.exists())

    def test_el_tooltip_del_cupo_no_queda_oculto_por_el_tema_del_encabezado(self):
        # El shell oculta los párrafos del hero; el texto del details debe
        # recuperar display al abrirse o el botón «i» parece no hacer nada.
        hoja = (Path(settings.BASE_DIR) / 'cuentas/static/cuentas/inicio_funcionario.css'
                ).read_text(encoding='utf-8')
        self.assertRegex(
            hoja,
            r'\.delegado-shell\s+\.inicio-f-hero\s+\.inicio-f-info\[open\]\s+'
            r'\.inicio-f-info-texto\s*\{[^}]*display\s*:\s*block',
        )

    def test_botones_de_ingreso_habilitados_con_etiquetas_y_urls_canonicas(self):
        respuesta = self.inicio()
        raiz = leer(respuesta.content.decode())
        esperados = {
            '+ Ingresar compromiso': reverse('actividades:compromiso_nuevo'),
            '+ Registrar actividad': reverse('actividades:actividad_realizada'),
        }
        for etiqueta, url in esperados.items():
            with self.subTest(boton=etiqueta):
                controles = buscar_controles(raiz, etiqueta)
                self.assertEqual(len(controles), 1)
                boton = controles[0]
                self.assertEqual(boton.tag, 'a')
                self.assertEqual(boton.attrs.get('href'), url)
                self.assertNotIn('disabled', boton.attrs)
                self.assertNotIn('aria-disabled', boton.attrs)
        compromiso = buscar_controles(raiz, '+ Ingresar compromiso')[0]
        actividad = buscar_controles(raiz, '+ Registrar actividad')[0]
        self.assertIn('sec', compromiso.clases())
        self.assertIn('inicio-f-btn-primario', actividad.clases())
        self.assertNotIn('sec', actividad.clases())

    def test_cupo_lleno_deshabilita_botones_nativos_con_tooltip(self):
        CupoDiario.objects.create(funcionario=self.funcionario, dia=HOY, usados=7)
        respuesta = self.inicio()
        self.assertContains(respuesta, '0 de 7 disponibles hoy')
        raiz = leer(respuesta.content.decode())
        for etiqueta in ('+ Ingresar compromiso', '+ Registrar actividad'):
            with self.subTest(boton=etiqueta):
                controles = buscar_controles(raiz, etiqueta)
                self.assertEqual(len(controles), 1)
                boton = controles[0]
                self.assertEqual(boton.tag, 'button')
                self.assertIn('disabled', boton.attrs)
                self.assertNotIn('href', boton.attrs)
                self.assertIn('límite diario compartido',
                              boton.attrs.get('title', '').lower())
        self.assertEqual(CupoDiario.objects.get().usados, 7)

    def test_ausencia_activa_muestra_explicacion_compacta_y_bloquea_ingresos(self):
        ausencia = Ausencia.objects.create(
            funcionario=self.funcionario, motivo=Ausencia.Motivo.LICENCIA_MEDICA,
            fecha_inicio=HOY - timedelta(days=1), dias=3, registrado_por=self.delegado,
            observaciones='Reposo indicado')
        respuesta = self.inicio()
        self.assertContains(respuesta, 'Ausencia justificada activa')
        self.assertContains(respuesta, ausencia.get_motivo_display())
        self.assertContains(respuesta, 'Reposo indicado')
        self.assertContains(respuesta, ausencia.fecha_reincorporacion.strftime('%d/%m/%Y'))
        raiz = leer(respuesta.content.decode())
        for etiqueta in ('+ Ingresar compromiso', '+ Registrar actividad'):
            with self.subTest(boton=etiqueta):
                controles = buscar_controles(raiz, etiqueta)
                self.assertEqual(len(controles), 1)
                boton = controles[0]
                self.assertEqual(boton.tag, 'button')
                self.assertIn('disabled', boton.attrs)
                self.assertIn('ausencia', boton.attrs.get('title', '').lower())

    def test_bloqueo_por_ausencia_vuelve_a_inicio_sin_copiado_obsoleto(self):
        Ausencia.objects.create(
            funcionario=self.funcionario, motivo=Ausencia.Motivo.VACACIONES,
            fecha_inicio=date.today(), dias=2, registrado_por=self.delegado)
        respuesta = self.client.get(reverse('actividades:registrar'))
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, 'Volver a Inicio')
        self.assertNotContains(respuesta, 'Mi ficha personal')

    def test_tarjetas_accion_en_orden_resaltan_corregir_y_enlazan_destinos(self):
        crear_asignacion(self.funcionario, self.item, objetivo=4)
        for _ in range(2):
            self.rechazada()
        self.crear_evidencia(self.crear_actividad())  # por validar
        self.crear_actividad()  # sin evidencia
        self.solicitud(-1)  # compromiso vencido
        self.solicitud(2)  # compromiso por vencer
        respuesta = self.inicio()
        raiz = leer(respuesta.content.decode())
        tarjetas = list(nodos(raiz, tag='a', clase='inicio-f-accion'))
        self.assertEqual(len(tarjetas), 4)
        acciones = respuesta.context['inicio_funcionario']['acciones']
        self.assertEqual(
            [list(nodos(t, clase='inicio-f-accion-etiqueta'))[0].texto() for t in tarjetas],
            ['Evidencias a corregir', 'Por validar', 'Sin evidencia',
             'Compromisos próximos / vencidos'])
        self.assertEqual(
            [list(nodos(t, clase='inicio-f-accion-cantidad'))[0].texto() for t in tarjetas],
            ['2', '1', '1', '2'])
        self.assertEqual([t.attrs.get('href') for t in tarjetas],
                         [a['url'] for a in acciones])
        self.assertIn('inicio-f-accion-alerta', tarjetas[0].clases())
        for tarjeta in tarjetas[1:]:
            self.assertNotIn('inicio-f-accion-alerta', tarjeta.clases())
        badges = list(nodos(raiz, clase='inicio-f-badge'))
        self.assertEqual([b.texto() for b in badges], ['Requiere acción'])
        self.assertEqual(list(nodos(tarjetas[0], clase='inicio-f-badge'))[0].texto(),
                         'Requiere acción')

    def test_ceros_en_tarjetas_usan_color_atenuado_sin_badge_de_accion(self):
        respuesta = self.inicio()
        raiz = leer(respuesta.content.decode())
        tarjetas = list(nodos(raiz, tag='a', clase='inicio-f-accion'))
        self.assertEqual(len(tarjetas), 4)
        for tarjeta in tarjetas:
            with self.subTest(tarjeta=tarjeta.attrs.get('href')):
                cantidad = list(nodos(tarjeta, clase='inicio-f-accion-cantidad'))[0]
                self.assertEqual(cantidad.texto(), '0')
                self.assertIn('inicio-f-cero', cantidad.clases())
                self.assertNotIn('inicio-f-accion-alerta', tarjeta.clases())
        self.assertNotContains(respuesta, 'Requiere acción')
        hoja = (Path(settings.BASE_DIR) / 'cuentas/static/cuentas/inicio_funcionario.css'
                ).read_text(encoding='utf-8')
        self.assertIn('--text-muted: var(--muted)', hoja)
        self.assertIn('color: var(--text-muted)', hoja)

    def test_progreso_con_semaforo_oficial_tope_120_referencia_y_enlace(self):
        # 0 % sin asignación: rojo y barra vacía.
        respuesta = self.inicio()
        self.assertContains(respuesta, 'dos-seg-bad')
        self.assertContains(respuesta, 'width:0%')
        # 50 % (1 de 2): ámbar y barra a la mitad.
        crear_asignacion(self.funcionario, self.item, objetivo=2)
        self.aprobada()
        respuesta = self.inicio()
        self.assertContains(respuesta, 'dos-seg-warn')
        self.assertContains(respuesta, 'width:50%')
        self.assertContains(respuesta, '50%')
        self.assertNotContains(respuesta, '% extra')
        # 120 % (3 de 2): esmeralda, barra topada al 100 % y badge del excedente.
        self.aprobada()
        self.aprobada()
        respuesta = self.inicio()
        self.assertContains(respuesta, 'dos-seg-ok')
        self.assertContains(respuesta, 'width:100%')
        self.assertContains(respuesta, '120%')
        self.assertContains(respuesta, '+20% extra')
        self.assertContains(respuesta, 'Referencia 80%')
        self.assertContains(respuesta, 'Trimestre demo')
        self.assertContains(respuesta, '01-10-2026')
        self.assertContains(respuesta, '31-12-2026')
        raiz = leer(respuesta.content.decode())
        enlaces = [n for n in nodos(raiz, tag='a')
                   if n.texto() == 'Ver mi progreso completo →']
        self.assertEqual(len(enlaces), 1)
        self.assertEqual(enlaces[0].attrs.get('href'),
                         respuesta.context['inicio_funcionario']['progreso']['url'])
        self.assertEqual(enlaces[0].attrs.get('href'),
                         reverse('agenda:perfil') + f'?periodo={self.periodo.pk}')

    def test_bandeja_pendientes_muestra_acciones_y_urls_directas(self):
        crear_asignacion(self.funcionario, self.item, objetivo=4)
        rechazada = self.rechazada(descripcion='Rechazo con acción directa')
        sin_evidencia = self.crear_actividad(descripcion='Falta subir evidencia')
        cercano = self.solicitud(1, descripcion='Compromiso cercano')
        respuesta = self.inicio()
        raiz = leer(respuesta.content.decode())
        filas = list(nodos(raiz, tag='li', clase='inicio-f-pendiente'))
        urgentes = respuesta.context['inicio_funcionario']['urgentes']
        self.assertEqual(len(filas), 3)
        self.assertEqual(len(urgentes), 3)
        for fila, item in zip(filas, urgentes):
            with self.subTest(codigo=item['codigo']):
                self.assertIn(item['codigo'], fila.texto())
                self.assertIn(item['titulo'], fila.texto())
                enlaces = [n for n in nodos(fila, tag='a')
                           if n.texto() == item['accion']]
                self.assertEqual(len(enlaces), 1)
                self.assertEqual(enlaces[0].attrs.get('href'), item['url'])
        acciones = {n.texto(): n.attrs.get('href') for fila in filas
                    for n in nodos(fila, tag='a')}
        self.assertEqual(acciones['Corregir'],
                         reverse('actividades:corregir', args=[rechazada.pk]))
        self.assertEqual(acciones['Subir evidencia'],
                         reverse('actividades:entregar', args=[sin_evidencia.pk]))
        self.assertEqual(acciones['Ver en El Tubo'],
                         reverse('actividades:solicitud_detalle', args=[cercano.pk]))

    def test_bandeja_pendientes_maximo_cinco_y_estado_vacio_formal(self):
        respuesta = self.inicio()
        self.assertContains(respuesta, 'No registra pendientes prioritarios para hoy.')
        raiz = leer(respuesta.content.decode())
        self.assertEqual(list(nodos(raiz, tag='li', clase='inicio-f-pendiente')), [])
        crear_asignacion(self.funcionario, self.item, objetivo=4)
        for dias in (1, 2, 3):
            self.solicitud(-dias)
        for _ in range(3):
            self.rechazada()
        respuesta = self.inicio()
        self.assertEqual(len(respuesta.context['inicio_funcionario']['urgentes']), 5)
        raiz = leer(respuesta.content.decode())
        filas = list(nodos(raiz, tag='li', clase='inicio-f-pendiente'))
        self.assertEqual(len(filas), 5)
        self.assertNotContains(respuesta, 'No registra pendientes prioritarios para hoy.')
