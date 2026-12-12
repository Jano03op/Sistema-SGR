"""Contratos de datos de tendencias de la pestaña Agenda (T1, S2–S4).

Prueba el contexto del GET público; el marcado visible se agrega en T2.
"""
from datetime import date, datetime, time, timedelta
from unittest.mock import patch

from django.test import override_settings
from django.urls import reverse
from django.utils import timezone

from actividades.models import Actividad, CambioActividad, CorreccionActividad, Evidencia, Solicitud
from actividades.tests.base import BaseActividades, HOY, crear_usuario
from cuentas.validadores import Rol
from indicadores.models import Periodo


def instante(dias):
    return timezone.make_aware(datetime.combine(HOY - timedelta(days=dias), time(12)))


@override_settings(PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])
class DashboardDelegadoAgendaTendenciasTests(BaseActividades):
    def setUp(self):
        self.enterContext(patch('django.utils.timezone.localdate', return_value=HOY))
        self.client.force_login(self.delegado)
        self.url = reverse('agenda:dashboard_analitico')

    def abrir(self, **parametros):
        return self.client.get(self.url, {'vista': 'agenda', 'periodo': self.periodo.pk, **parametros})

    def tendencias(self, **parametros):
        respuesta = self.abrir(**parametros)
        self.assertEqual(respuesta.status_code, 200)
        return respuesta, respuesta.context['agenda']['tendencias']

    def compromiso(self, estado, creada, **datos):
        fila = Solicitud.objects.create(**{
            'funcionario': self.funcionario, 'creador': self.delegado, 'item': self.item,
            'descripcion': 'Descripción privada', 'contacto': 'Contacto privado',
            'estado': estado, 'fecha_limite': HOY, **datos,
        })
        Solicitud.objects.filter(pk=fila.pk).update(
            creada_en=timezone.make_aware(datetime.combine(creada, time(12))))
        return fila

    def decidir_evidencia(self, actividad, estado=Evidencia.Estado.APROBADA, validada=None, puntuar=None):
        evidencia = self.crear_evidencia(actividad)
        Evidencia.objects.filter(pk=evidencia.pk).update(estado=estado, validada_en=validada)
        if puntuar is not None:
            Actividad.objects.filter(pk=actividad.pk).update(puntuar=puntuar)
        return actividad

    def correccion(self, actividad, **estado):
        fila = CorreccionActividad.objects.create(actividad=actividad, actor=self.delegado,
                                                  motivo='Corregir', foto_original='original.png')
        CorreccionActividad.objects.filter(pk=fila.pk).update(**estado)
        return fila

    def test_flujo_semanal_agrupa_lunes_recorta_hoy_y_excluye_ajenos(self):
        otro = crear_usuario('otro@example.com', Rol.FUNCIONARIO, self.otra_delegacion, self.cargo)
        self.compromiso(Solicitud.Estado.INGRESADO, date(2026, 10, 1))
        self.compromiso(Solicitud.Estado.PENDIENTE, date(2026, 10, 2))
        self.compromiso(Solicitud.Estado.RETIRADO, date(2026, 10, 2))
        self.compromiso(Solicitud.Estado.INGRESADO, date(2026, 10, 6),
                        funcionario=otro, item=self.item_otra_delegacion)
        self.compromiso(Solicitud.Estado.EN_PROCESO, date(2026, 10, 13))
        self.compromiso(Solicitud.Estado.REALIZADO, date(2026, 9, 20),
                        actividad=self.crear_actividad(fecha=date(2026, 10, 13)))
        self.compromiso(Solicitud.Estado.REALIZADO, date(2026, 10, 13),
                        actividad=self.crear_actividad(fecha=date(2026, 10, 14)))
        _, tendencias = self.tendencias()
        semanal = tendencias['semanal']
        self.assertEqual(semanal['semanas'], [
            {'inicio': date(2026, 9, 28), 'creadas': 2, 'cerradas': 0},
            {'inicio': date(2026, 10, 5), 'creadas': 0, 'cerradas': 0},
            {'inicio': date(2026, 10, 12), 'creadas': 2, 'cerradas': 2},
        ])
        self.assertEqual(semanal['hasta'], HOY)
        self.assertEqual((semanal['total_creadas'], semanal['total_cerradas'],
                          semanal['neto'], semanal['maximo']), (4, 2, 2, 2))
        self.assertEqual(semanal['creadas'], [
            {'x': 0.0, 'y': 1.0, 'cx': 28.0, 'cy': 20.0, 'valor': 2, 'semana': date(2026, 9, 28),
             'etiqueta': 'Semana del 28/9: 2 creadas'},
            {'x': 0.5, 'y': 0.0, 'cx': 240.0, 'cy': 180.0, 'valor': 0, 'semana': date(2026, 10, 5),
             'etiqueta': 'Semana del 5/10: 0 creadas'},
            {'x': 1.0, 'y': 1.0, 'cx': 452.0, 'cy': 20.0, 'valor': 2, 'semana': date(2026, 10, 12),
             'etiqueta': 'Semana del 12/10: 2 creadas'},
        ])
        self.assertEqual(semanal['cerradas'], [
            {'x': 0.0, 'y': 0.0, 'cx': 28.0, 'cy': 180.0, 'valor': 0, 'semana': date(2026, 9, 28),
             'etiqueta': 'Semana del 28/9: 0 cerradas'},
            {'x': 0.5, 'y': 0.0, 'cx': 240.0, 'cy': 180.0, 'valor': 0, 'semana': date(2026, 10, 5),
             'etiqueta': 'Semana del 5/10: 0 cerradas'},
            {'x': 1.0, 'y': 1.0, 'cx': 452.0, 'cy': 20.0, 'valor': 2, 'semana': date(2026, 10, 12),
             'etiqueta': 'Semana del 12/10: 2 cerradas'},
        ])
        self.assertEqual(semanal['eje_x'], [
            {'x': 0.0, 'cx': 28.0, 'etiqueta': '28/9'}, {'x': 0.5, 'cx': 240.0, 'etiqueta': '5/10'},
            {'x': 1.0, 'cx': 452.0, 'etiqueta': '12/10'}])
        self.assertEqual(semanal['grafico'], {
            'ancho': 480, 'alto': 200, 'pad_x': 28, 'pad_y': 20,
            'leyenda': {'creadas': 'Creadas', 'cerradas': 'Cerradas'},
            'linea_creadas': '28,20 240,180 452,20', 'linea_cerradas': '28,180 240,180 452,20'})
        self.assertEqual(semanal['resumen'], 'Creadas > cerradas en 1 de 3 semanas: neto +2.')
        self.assertEqual(semanal['nota'],
                         'Entradas y cierres observados por semana; no es un inventario del pendiente histórico.')

    def test_estado_trabajo_y_decisiones_sin_doble_conteo(self):
        estado = Solicitud.Estado
        self.compromiso(estado.INGRESADO, date(2026, 10, 2))
        self.compromiso(estado.PENDIENTE, date(2026, 10, 2))
        self.compromiso(estado.EN_PROCESO, date(2026, 10, 3))
        self.compromiso(estado.POR_VERIFICAR, date(2026, 10, 3))
        self.compromiso(estado.RETIRADO, date(2026, 10, 4))
        aprobado = self.crear_actividad(fecha=HOY, puntuar=True,
                                        tipo_confirmado='ejecucion', beneficiario_confirmado='otro')
        self.decidir_evidencia(aprobado)
        historico = self.crear_actividad(fecha=HOY, puntuar=True)
        self.decidir_evidencia(historico, validada=instante(3))
        rechazado = self.crear_actividad(fecha=HOY, puntuar=False)
        sin_aprobar = self.crear_actividad(fecha=HOY)
        self.decidir_evidencia(sin_aprobar, estado=Evidencia.Estado.PENDIENTE)
        por_corregir = self.crear_actividad(fecha=HOY)
        self.decidir_evidencia(por_corregir, validada=instante(9))
        self.correccion(por_corregir, solicitada_en=instante(5))
        enviada = self.crear_actividad(fecha=HOY, puntuar=False)
        self.decidir_evidencia(enviada, validada=instante(1))
        self.correccion(enviada, estado='enviada', solicitada_en=instante(4))
        espera_puntaje = self.crear_actividad(fecha=HOY)
        self.decidir_evidencia(espera_puntaje, validada=instante(2))
        self.correccion(espera_puntaje, estado='aprobada')
        for actividad in (aprobado, historico, rechazado, sin_aprobar, por_corregir, enviada, espera_puntaje):
            self.compromiso(estado.REALIZADO, date(2026, 10, 8), actividad=actividad)
        _, tendencias = self.tendencias()
        trabajo = tendencias['trabajo']
        self.assertEqual([(s['etiqueta'], s['valor']) for s in trabajo['segmentos']],
                         [('Ingresado', 1), ('Pendiente', 1), ('En proceso', 2), ('Realizado', 7)])
        self.assertEqual(trabajo['total'], 11)
        self.assertEqual(trabajo['nota'], 'Por verificar se cuenta dentro de En proceso.')
        decisiones = tendencias['decisiones']
        self.assertEqual([(s['etiqueta'], s['valor']) for s in decisiones['segmentos']],
                         [('Aprobado', 1), ('A corregir', 2), ('Rechazado', 1), ('Por decidir', 3)])
        self.assertEqual(decisiones['total'], 7)
        self.assertEqual(decisiones['nota'],
                         'La evidencia aprobada no es una decisión: solo el puntaje explícito cuenta.')
        self.assertEqual(decisiones['espera'],
                         {'mediana': 3.5, 'maximo': 5, 'desconocidos': 1, 'pendientes': 5})

    def test_estado_y_decisiones_usan_el_periodo_por_plazo_no_la_creacion(self):
        # Creados en el período anterior pero con plazo en el período: están en el
        # estado y las decisiones, no en el flujo semanal.
        self.compromiso(Solicitud.Estado.INGRESADO, date(2026, 9, 10), fecha_limite=date(2026, 10, 20))
        self.compromiso(Solicitud.Estado.REALIZADO, date(2026, 9, 12), fecha_limite=date(2026, 10, 20),
                        actividad=self.crear_actividad(fecha=date(2026, 10, 10)))
        # Recíproco: creado en el período pero con plazo fuera, solo aparece en el flujo.
        self.compromiso(Solicitud.Estado.PENDIENTE, HOY, fecha_limite=date(2026, 9, 25))
        _, tendencias = self.tendencias()
        trabajo = tendencias['trabajo']
        self.assertEqual(trabajo['subtitulo'], 'Compromisos del período por fecha límite.')
        self.assertEqual([(s['etiqueta'], s['valor']) for s in trabajo['segmentos']],
                         [('Ingresado', 1), ('Pendiente', 0), ('En proceso', 0), ('Realizado', 1)])
        decisiones = tendencias['decisiones']
        self.assertEqual(decisiones['subtitulo'], 'Realizados del período por fecha límite.')
        self.assertEqual([(s['etiqueta'], s['valor']) for s in decisiones['segmentos']],
                         [('Aprobado', 0), ('A corregir', 0), ('Rechazado', 0), ('Por decidir', 1)])
        self.assertEqual(decisiones['espera'],
                         {'mediana': None, 'maximo': None, 'desconocidos': 1, 'pendientes': 1})
        semanal = tendencias['semanal']
        self.assertNotIn(date(2026, 9, 7), [s['inicio'] for s in semanal['semanas']])
        self.assertEqual(semanal['total_creadas'], 1)
        self.assertEqual(semanal['semanas'][-1], {'inicio': date(2026, 10, 12), 'creadas': 1, 'cerradas': 0})

    def test_periodo_que_empieza_en_la_misma_semana_tras_hoy_no_dibuja_punto_cero(self):
        # El período demo comparte calendario; se acorta para poder registrar otro abierto.
        Periodo.objects.filter(pk=self.periodo.pk).update(fecha_fin=date(2026, 10, 16))
        futuro = Periodo.objects.create(nombre='Misma semana', fecha_inicio=date(2026, 10, 17),
                                        fecha_fin=date(2026, 12, 31), abierto=True)
        _, tendencias = self.tendencias(periodo=futuro.pk)
        semanal = tendencias['semanal']
        self.assertEqual(semanal['semanas'], [])
        self.assertEqual(semanal['grafico']['linea_creadas'], '')
        self.assertEqual(semanal['resumen'], 'Sin semanas en el período seleccionado.')

    def test_decision_espera_solo_desconocida(self):
        sin_aprobar = self.crear_actividad(fecha=HOY)
        self.decidir_evidencia(sin_aprobar, estado=Evidencia.Estado.PENDIENTE)
        self.compromiso(Solicitud.Estado.REALIZADO, date(2026, 10, 8), actividad=sin_aprobar)
        _, tendencias = self.tendencias()
        self.assertEqual(tendencias['decisiones']['espera'],
                         {'mediana': None, 'maximo': None, 'desconocidos': 1, 'pendientes': 1})

    def test_decision_no_inventa_edad_con_evidencia_rechazada(self):
        # Evidencia rechazada y puntaje sin decidir: la fecha de la validación
        # rechazada no es una aprobación documentada; la edad queda desconocida.
        rechazada = self.crear_actividad(fecha=HOY)
        self.decidir_evidencia(rechazada, estado=Evidencia.Estado.RECHAZADA, validada=instante(5))
        self.compromiso(Solicitud.Estado.REALIZADO, date(2026, 10, 8), actividad=rechazada)
        _, tendencias = self.tendencias()
        decisiones = tendencias['decisiones']
        self.assertEqual([(s['etiqueta'], s['valor']) for s in decisiones['segmentos']],
                         [('Aprobado', 0), ('A corregir', 0), ('Rechazado', 0), ('Por decidir', 1)])
        self.assertEqual(decisiones['espera'],
                         {'mediana': None, 'maximo': None, 'desconocidos': 1, 'pendientes': 1})

    def test_periodo_cerrado_mantiene_conteos_y_omite_esperas_vivas(self):
        estado = Solicitud.Estado
        self.compromiso(estado.INGRESADO, date(2026, 10, 2))
        aprobado = self.crear_actividad(fecha=HOY, puntuar=True,
                                        tipo_confirmado='ejecucion', beneficiario_confirmado='otro')
        self.decidir_evidencia(aprobado, validada=instante(3))
        self.compromiso(estado.REALIZADO, date(2026, 10, 8), actividad=aprobado)
        self.periodo.abierto = False
        self.periodo.save(update_fields=['abierto'])
        respuesta, tendencias = self.tendencias()
        self.assertEqual([s['inicio'] for s in tendencias['semanal']['semanas']],
                         [date(2026, 9, 28), date(2026, 10, 5), date(2026, 10, 12)])
        self.assertEqual(tendencias['semanal']['total_creadas'], 2)
        self.assertEqual([(s['etiqueta'], s['valor']) for s in tendencias['decisiones']['segmentos']],
                         [('Aprobado', 1), ('A corregir', 0), ('Rechazado', 0), ('Por decidir', 0)])
        self.assertIsNone(tendencias['decisiones']['espera'])
        self.assertIsNone(respuesta.context['agenda']['esperas_medias'])
        self.assertNotIn('esperas', respuesta.context['agenda'])

    def test_periodo_futuro_sin_semanas_ni_datos(self):
        futuro = Periodo.objects.create(nombre='Futuro', fecha_inicio=date(2027, 1, 1),
                                        fecha_fin=date(2027, 3, 31), abierto=True)
        _, tendencias = self.tendencias(periodo=futuro.pk)
        self.assertEqual(tendencias['semanal']['semanas'], [])
        self.assertEqual(tendencias['semanal']['resumen'], 'Sin semanas en el período seleccionado.')
        self.assertEqual(tendencias['trabajo']['total'], 0)
        self.assertIsNone(tendencias['decisiones']['espera'])

    def test_mediana_y_maximo_por_etapa(self):
        for dias in (2, 3):
            evidencia = self.crear_evidencia(self.crear_actividad(fecha=HOY - timedelta(days=10)))
            Evidencia.objects.filter(pk=evidencia.pk).update(subida_en=instante(dias))
            CambioActividad.objects.create(actividad=evidencia.actividad, usuario=self.funcionario,
                                           accion=CambioActividad.Accion.EVIDENCIA_ENTREGADA)
        self.crear_evidencia(self.crear_actividad(fecha=HOY - timedelta(days=10)))
        self.correccion(self.crear_actividad(fecha=HOY), solicitada_en=instante(8))
        respuesta, _ = self.tendencias()
        self.assertEqual(respuesta.context['agenda']['esperas_medias'], [
            {'etapa': 'evidencia', 'nombre': 'Por verificar', 'total': 3, 'mediana': 2.5,
             'maximo': 3, 'desconocidos': 1},
            {'etapa': 'puntaje', 'nombre': 'Puntaje pendiente', 'total': 0, 'mediana': None,
             'maximo': None, 'desconocidos': 0},
            {'etapa': 'seguimiento', 'nombre': 'En proceso · corrección', 'total': 1, 'mediana': 8,
             'maximo': 8, 'desconocidos': 0},
        ])
