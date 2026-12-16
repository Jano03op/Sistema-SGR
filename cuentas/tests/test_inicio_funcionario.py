"""Contrato HTTP público del inicio operativo del Funcionario (T1, S1–S4).

Todo se lee desde ``GET /cuentas/inicio/``: mismo contexto canónico de la ficha
resumen para el propio funcionario, cupo diario compartido sin inicializar ni
escribir contadores, cuatro acciones con sus destinos reales y una bandeja de
hasta cinco pendientes que mezcla actividades propias rechazadas o sin
evidencia con compromisos propios vencidos o próximos a vencer.
"""
from datetime import date, datetime, timedelta, timezone as dt_timezone
from unittest.mock import patch
from urllib.parse import parse_qs, urlparse

from django.test import override_settings
from django.urls import reverse

from actividades.cupos import CupoDiario, resumen_cupo_diario
from actividades.models import Actividad, CorreccionActividad, Evidencia, Solicitud
from actividades.tests.base import HOY, BaseActividades, crear_asignacion, crear_usuario
from agenda import ficha_coordinador
from cuentas.models import Ausencia
from cuentas.validadores import Rol
from indicadores.models import Periodo
from organizacion.models import ReglaAlerta


@override_settings(PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])
class InicioFuncionarioTests(BaseActividades):
    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.companero = crear_usuario(
            'companero.inicio@example.com', Rol.FUNCIONARIO, cls.delegacion, cls.cargo)
        cls.ajeno = crear_usuario(
            'ajeno.inicio@example.com', Rol.FUNCIONARIO, cls.otra_delegacion, cls.cargo)

    def setUp(self):
        # El mediodía de HOY en UTC sigue siendo HOY en America/Santiago.
        self.enterContext(patch(
            'django.utils.timezone.now',
            return_value=datetime(2026, 10, 15, 15, tzinfo=dt_timezone.utc)))
        self.enterContext(patch('django.utils.timezone.localdate', return_value=HOY))
        self.client.force_login(self.funcionario)

    # ---------- ayudas ----------

    def inicio(self, usuario=None, **parametros):
        if usuario is not None:
            self.client.force_login(usuario)
        respuesta = self.client.get(reverse('cuentas:inicio'), parametros)
        self.assertEqual(respuesta.status_code, 200)
        return respuesta

    def datos(self, respuesta):
        self.assertIn('inicio_funcionario', respuesta.context,
                      'El inicio del Funcionario debe publicar el contexto «inicio_funcionario».')
        return respuesta.context['inicio_funcionario']

    def accion(self, respuesta, clave):
        acciones = {item['clave']: item for item in self.datos(respuesta)['acciones']}
        self.assertIn(clave, acciones)
        return acciones[clave]

    def solicitud(self, dias=0, **cambios):
        datos = dict(
            funcionario=self.funcionario, creador=self.funcionario, item=self.item,
            descripcion='Compromiso (dato ficticio)', contacto='Vecino Demo',
            telefono='+56912345678', fecha_limite=HOY + timedelta(days=dias))
        datos.update(cambios)
        return Solicitud.objects.create(**datos)

    def rechazada(self, delegado=None, **cambios):
        evidencia = self.crear_evidencia(self.crear_actividad(**cambios))
        evidencia.rechazar(delegado or self.delegado, 'Foto borrosa')
        return evidencia

    def estado(self):
        modelos = (Actividad, Evidencia, Solicitud, CupoDiario, CorreccionActividad)
        return [list(modelo.objects.order_by('pk').values()) for modelo in modelos]

    # ---------- contexto canónico, día y cupo ----------

    def test_contexto_publico_igual_a_la_ficha_canonica_y_sin_escrituras(self):
        crear_asignacion(self.funcionario, self.item, objetivo=4)
        self.crear_evidencia(self.crear_actividad())
        antes = self.estado()
        respuesta = self.inicio()
        datos = self.datos(respuesta)
        ficha = ficha_coordinador.ficha(self.funcionario, self.periodo, actor=self.funcionario)
        for clave in ('persona', 'delegacion', 'filas', 'filas_meta', 'total', 'conteos',
                      'reconocimiento', 'cumplimiento_cargo', 'ausencias_periodo',
                      'dias_ausencia', 'ajuste_metas', 'registros_reconocimiento',
                      'motivos_ausencia', 'ver_ausencias', 'ver_registros'):
            with self.subTest(clave=clave):
                self.assertIn(clave, respuesta.context)
                self.assertEqual(respuesta.context[clave], ficha[clave])
        # Contrato legado del inicio preservado para la plantilla actual.
        self.assertEqual(respuesta.context['periodo'], self.periodo)
        self.assertEqual(respuesta.context['total'], ficha['total'])
        self.assertEqual(respuesta.context['filas'], ficha['filas'])
        self.assertEqual(respuesta.context['conteos'], ficha['conteos'])
        self.assertEqual(respuesta.context['cupo_diario'],
                         resumen_cupo_diario(self.funcionario.pk))
        self.assertIsNone(respuesta.context['ausencia_activa'])
        # Día y cupo computados con el servicio canónico, sin inicializar contador.
        self.assertEqual(datos['fecha'], HOY)
        self.assertEqual(datos['periodo'], self.periodo)
        self.assertTrue(datos['periodo_abierto'])
        self.assertEqual(datos['cupo']['limite'], 7)
        self.assertEqual(datos['cupo']['disponibles'], 6)
        self.assertEqual(datos['cupo']['usados'], 1)
        self.assertFalse(datos['cupo']['lleno'])
        self.assertEqual(datos['cupo']['texto'], '6 de 7 disponibles hoy')
        self.assertEqual(
            datos['cupo']['tooltip'],
            'Límite diario compartido entre actividades y compromisos de El Tubo')
        self.assertTrue(datos['cupo']['mostrar_tooltip'])
        self.assertEqual(datos['progreso']['total'], ficha['total'])
        self.assertEqual(datos['progreso']['reconocimiento'], ficha['reconocimiento'])
        self.assertEqual(datos['progreso']['periodo'], self.periodo)
        self.assertEqual(datos['progreso']['url'],
                         reverse('agenda:perfil') + f'?periodo={self.periodo.pk}')
        # Botones de ingreso habilitados con sus rutas canónicas existentes.
        self.assertEqual(datos['ingresos']['actividad']['url'],
                         reverse('actividades:actividad_realizada'))
        self.assertEqual(datos['ingresos']['compromiso']['url'],
                         reverse('actividades:compromiso_nuevo'))
        for boton in datos['ingresos'].values():
            self.assertFalse(boton['deshabilitado'])
            self.assertEqual(boton['tooltip'], '')
        # Dos GET idénticos no mutan datos ni inicializan el contador de cupo.
        segunda = self.inicio()
        self.assertEqual(self.datos(segunda), datos)
        self.assertEqual(self.estado(), antes)
        self.assertFalse(CupoDiario.objects.exists())

    def test_cupo_al_limite_deshabilita_ambos_ingresos_con_tooltip(self):
        CupoDiario.objects.create(funcionario=self.funcionario, dia=HOY, usados=6)
        parcial = self.inicio()
        self.assertEqual(self.datos(parcial)['cupo']['disponibles'], 1)
        self.assertEqual(self.datos(parcial)['cupo']['usados'], 6)
        self.assertFalse(self.datos(parcial)['cupo']['lleno'])
        self.assertFalse(self.datos(parcial)['ingresos']['actividad']['deshabilitado'])
        self.assertFalse(self.datos(parcial)['ingresos']['compromiso']['deshabilitado'])

        CupoDiario.objects.filter(pk__isnull=False).update(usados=7)
        lleno = self.inicio()
        datos = self.datos(lleno)
        self.assertTrue(datos['cupo']['lleno'])
        self.assertEqual(datos['cupo']['disponibles'], 0)
        self.assertEqual(datos['cupo']['usados'], 7)
        self.assertEqual(datos['cupo']['texto'], '0 de 7 disponibles hoy')
        for clave in ('actividad', 'compromiso'):
            with self.subTest(boton=clave):
                self.assertTrue(datos['ingresos'][clave]['deshabilitado'])
                self.assertTrue(datos['ingresos'][clave]['tooltip'])
        self.assertEqual(CupoDiario.objects.get().usados, 7)

    def test_ausencia_activa_bloquea_los_ingresos_aunque_haya_cupo(self):
        ausencia = Ausencia.objects.create(
            funcionario=self.funcionario, motivo=Ausencia.Motivo.LICENCIA_MEDICA,
            fecha_inicio=HOY - timedelta(days=1), dias=3, registrado_por=self.delegado)
        respuesta = self.inicio()
        datos = self.datos(respuesta)
        self.assertEqual(datos['ausencia_activa'], ausencia)
        self.assertEqual(respuesta.context['ausencia_activa'], ausencia)
        self.assertFalse(datos['cupo']['lleno'])
        for clave in ('actividad', 'compromiso'):
            with self.subTest(boton=clave):
                self.assertTrue(datos['ingresos'][clave]['deshabilitado'])
                self.assertIn('ausencia', datos['ingresos'][clave]['tooltip'].lower())
        # El contrato legado de la plantilla actual conserva el aviso de ausencia.
        self.assertContains(respuesta, 'Ausencia justificada activa')

    # ---------- cuatro acciones, destinos reales y alcance ----------

    def test_cuatro_acciones_cuentan_solo_propio_y_sus_urls_filtran_lo_mismo(self):
        crear_asignacion(self.funcionario, self.item, objetivo=4)
        for _ in range(2):
            self.rechazada()
        for _ in range(2):
            self.crear_evidencia(self.crear_actividad())
        for _ in range(2):
            self.crear_actividad()
        # Urgentes propios: uno vencido dentro del período y uno por vencer.
        self.solicitud(-1, descripcion='Compromiso vencido propio')
        self.solicitud(2, descripcion='Compromiso cercano propio')
        # Fuera del período y fuera del alcance: no cuentan ni aparecen.
        self.solicitud(-25, descripcion='Compromiso de período anterior')
        self.rechazada(funcionario=self.companero, descripcion='Rechazo de colega')
        self.crear_actividad(funcionario=self.companero, descripcion='Sin evidencia de colega')
        self.solicitud(funcionario=self.companero, creador=self.companero, dias=-1,
                       descripcion='Compromiso de colega')
        self.rechazada(delegado=self.delegado_ajeno, funcionario=self.ajeno,
                       item=self.item_otra_delegacion, descripcion='Rechazo ajeno')
        self.solicitud(funcionario=self.ajeno, creador=self.ajeno,
                       item=self.item_otra_delegacion, dias=-1,
                       descripcion='Compromiso ajeno')

        respuesta = self.inicio()
        self.assertEqual([item['clave'] for item in self.datos(respuesta)['acciones']],
                         ['corregir', 'por_validar', 'sin_evidencia', 'compromisos'])
        esperados = {'corregir': 2, 'por_validar': 2, 'sin_evidencia': 2, 'compromisos': 2}
        for clave, cantidad in esperados.items():
            with self.subTest(accion=clave):
                accion = self.accion(respuesta, clave)
                self.assertEqual(accion['cantidad'], cantidad)
                destino = self.client.get(accion['url'])
                self.assertEqual(destino.status_code, 200,
                                 f'El destino de «{clave}» debe existir y responder 200.')
                if clave == 'compromisos':
                    self.assertEqual(
                        destino.context['seguimiento']['pagina'].paginator.count, cantidad)
                    self.assertNotContains(destino, 'Compromiso de colega')
                    self.assertNotContains(destino, 'Compromiso ajeno')
                    self.assertNotContains(destino, 'Compromiso de período anterior')
                    consulta = parse_qs(urlparse(accion['url']).query)
                    self.assertEqual(consulta['solicitud_urgencia'], ['abiertas'])
                    self.assertEqual(consulta['solicitud_funcionario'],
                                     [str(self.funcionario.pk)])
                    self.assertEqual(consulta['solicitud_desde'],
                                     [self.periodo.fecha_inicio.isoformat()])
                    self.assertEqual(consulta['solicitud_hasta'],
                                     [(HOY + timedelta(days=7)).isoformat()])
                else:
                    self.assertEqual(destino.context['actividades'].paginator.count, cantidad)
                    self.assertNotContains(destino, 'Rechazo de colega')
                    self.assertNotContains(destino, 'Rechazo ajeno')
                    self.assertNotContains(destino, 'Sin evidencia de colega')

    # ---------- bandeja prioritaria: mezcla, orden, tope y estado vacío ----------

    def test_bandeja_prioritaria_mezcla_tipos_orden_urgencia_y_tope_cinco(self):
        crear_asignacion(self.funcionario, self.item, objetivo=4)
        vencidas = [self.solicitud(-dias, descripcion=f'Vencido {dias}')
                    for dias in (1, 5, 3)]
        rechazadas = [self.rechazada(fecha=HOY - timedelta(days=dias),
                                     descripcion=f'Rechazo {dias}')
                      for dias in (1, 3)]
        cerca = self.solicitud(1, descripcion='Próximo a vencer')
        sin_evidencia = self.crear_actividad(fecha=HOY - timedelta(days=2),
                                             descripcion='Sin evidencia propia')
        self.solicitud(30, descripcion='En plazo lejano')
        self.solicitud(-2, estado='realizado', actividad=self.crear_actividad(),
                       descripcion='Compromiso realizado')
        self.solicitud(-4, estado='retirado', descripcion='Compromiso retirado')

        datos = self.datos(self.inicio())
        items = datos['urgentes']
        self.assertEqual(len(items), 5)
        # Primero las vencidas por fecha límite más antigua; luego las rechazadas.
        self.assertEqual([item['urgencia'] for item in items],
                         ['vencida', 'vencida', 'vencida', 'rechazada', 'rechazada'])
        self.assertEqual([item['codigo'] for item in items[:3]],
                         [s.codigo for s in sorted(vencidas, key=lambda s: (s.fecha_limite, s.pk))])
        self.assertEqual([item['codigo'] for item in items[3:]],
                         [a.actividad.codigo
                          for a in sorted(rechazadas, key=lambda e: (e.actividad.fecha, e.actividad.pk))])
        for item in items[:3]:
            self.assertEqual(item['tipo'], 'compromiso')
            self.assertEqual(item['accion'], 'Ver en El Tubo')
            self.assertEqual(
                item['url'],
                reverse('actividades:solicitud_detalle', args=[int(item['codigo'].split('-')[1])]))
        for item, evidencia in zip(items[3:], sorted(
                rechazadas, key=lambda e: (e.actividad.fecha, e.actividad.pk))):
            self.assertEqual(item['tipo'], 'actividad')
            self.assertEqual(item['accion'], 'Corregir')
            self.assertEqual(item['url'], reverse('actividades:corregir', args=[evidencia.pk]))
        excluidos = {cerca.codigo, sin_evidencia.codigo}
        self.assertTrue(excluidos.isdisjoint({item['codigo'] for item in items}))
        self.assertEqual(datos['total_compromisos_urgentes'], 4)

    def test_bandeja_ordena_cerca_de_vencer_y_sin_evidencia_con_acciones_reales(self):
        crear_asignacion(self.funcionario, self.item, objetivo=4)
        cercano = self.solicitud(0, descripcion='Vence hoy')
        rechazo = self.rechazada(fecha=HOY - timedelta(days=1), descripcion='Requiere corrección')
        sin_evidencia = self.crear_actividad(fecha=HOY - timedelta(days=2),
                                             descripcion='Falta subir foto')
        datos = self.datos(self.inicio())
        items = datos['urgentes']
        self.assertEqual([item['urgencia'] for item in items],
                         ['rechazada', 'por_vencer', 'sin_evidencia'])
        self.assertEqual(items[2]['tipo'], 'actividad')
        self.assertEqual(items[2]['accion'], 'Subir evidencia')
        self.assertEqual(items[2]['url'], reverse('actividades:entregar', args=[sin_evidencia.pk]))
        self.assertEqual(items[1]['tipo'], 'compromiso')
        self.assertEqual(items[1]['accion'], 'Ver en El Tubo')
        self.assertEqual(items[1]['url'],
                         reverse('actividades:solicitud_detalle', args=[cercano.pk]))
        self.assertEqual(items[1]['texto_plazo'], 'Por vencer')
        self.assertEqual(items[1]['texto'], 'Esta solicitud vence hoy')
        self.assertEqual(items[0]['url'], reverse('actividades:corregir',
                                                  args=[rechazo.pk]))
        # Ambas acciones directas existen para el dueño.
        self.assertEqual(self.client.get(items[0]['url']).status_code, 200)
        self.assertEqual(self.client.get(items[2]['url']).status_code, 200)
        self.assertEqual(self.client.get(items[1]['url']).status_code, 200)

    def test_ventana_de_plazo_usa_la_configuracion_de_alertas(self):
        regla = ReglaAlerta.objects.get(tipo='por_vencer')
        regla.dias_anticipacion = 2
        regla.save()
        dentro = self.solicitud(2, descripcion='Dentro de la ventana')
        fuera = self.solicitud(3, descripcion='Fuera de la ventana')
        datos = self.datos(self.inicio())
        codigos = {item['codigo'] for item in datos['urgentes']}
        self.assertIn(dentro.codigo, codigos)
        self.assertNotIn(fuera.codigo, codigos)
        self.assertEqual(self.accion(self.inicio(), 'compromisos')['cantidad'], 1)

    def test_sin_asignaciones_y_sin_pendientes_bandeja_vacia(self):
        # El funcionario base no tiene asignaciones ni evidencias ni compromisos.
        respuesta = self.inicio()
        datos = self.datos(respuesta)
        self.assertEqual(respuesta.context['filas_meta'], [])
        self.assertEqual(respuesta.context['filas'], [])
        self.assertEqual(respuesta.context['total'], 0)
        self.assertEqual(respuesta.context['conteos'],
                         {'total': 0, 'aprobadas': 0, 'pendientes': 0,
                          'rechazadas': 0, 'sin_evidencia': 0})
        self.assertEqual(datos['urgentes'], [])
        self.assertEqual(datos['total_compromisos_urgentes'], 0)
        self.assertEqual([item['cantidad'] for item in datos['acciones']], [0, 0, 0, 0])
        # El destino de compromisos con el propio filtro es válido aun sin filas.
        destino = self.client.get(datos['acciones'][3]['url'])
        self.assertEqual(destino.status_code, 200)
        self.assertEqual(destino.context['seguimiento']['total'], 0)
        # Y sin ninguna evidencia tampoco se inventan alertas.
        self.assertFalse(CupoDiario.objects.exists())

    def test_periodo_cerrado_no_filtra_solicitudes_antiguas(self):
        anterior = Periodo.objects.create(
            nombre='Anterior demo', fecha_inicio=date(2026, 7, 1),
            fecha_fin=date(2026, 9, 30), abierto=False)
        vieja = self.solicitud(fecha_limite=date(2026, 9, 20),
                               descripcion='Solicitud de período cerrado')
        propia = self.solicitud(-1, descripcion='Solicitud vigente')
        datos = self.datos(self.inicio())
        self.assertEqual(datos['total_compromisos_urgentes'], 1)
        self.assertEqual([item['codigo'] for item in datos['urgentes']], [propia.codigo])
        self.assertNotIn(vieja.codigo, {item['codigo'] for item in datos['urgentes']})

        # Sin período abierto no se filtra urgencia de un corte anterior.
        Periodo.objects.update(abierto=False)
        sin_periodo = self.inicio()
        datos_vacios = self.datos(sin_periodo)
        self.assertIsNone(sin_periodo.context['periodo'])
        self.assertFalse(datos_vacios['periodo_abierto'])
        self.assertEqual(datos_vacios['urgentes'], [])
        self.assertEqual(datos_vacios['total_compromisos_urgentes'], 0)
        self.assertEqual(self.accion(sin_periodo, 'compromisos')['cantidad'], 0)
        destino = self.client.get(self.accion(sin_periodo, 'compromisos')['url'])
        self.assertEqual(destino.status_code, 200)
        self.assertEqual(destino.context['seguimiento']['total'], 0)
        self.assertEqual(anterior.pk, anterior.pk)
