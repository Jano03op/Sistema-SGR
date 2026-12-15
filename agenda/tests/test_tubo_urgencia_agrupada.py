"""Contrato prefiltrado del Tubo para compromisos urgentes propios (T1/S1).

La combinación aditiva de filtros existentes —abiertos, rango de plazo del
período hasta la ventana configurada y responsable propio— produce exactamente
la unión de vencidos y próximos a vencer, sin exponer a otros funcionarios.
"""
from datetime import timedelta
from unittest.mock import patch

from django.test import override_settings
from django.urls import reverse

from actividades.models import Solicitud
from actividades.tests.base import HOY, BaseActividades, crear_usuario
from cuentas.validadores import Rol
from organizacion.models import ReglaAlerta


@override_settings(PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])
class TuboUrgenciaAgrupadaTests(BaseActividades):
    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.companero = crear_usuario(
            'companero.tubo@example.com', Rol.FUNCIONARIO, cls.delegacion, cls.cargo)
        cls.ajeno = crear_usuario(
            'ajeno.tubo@example.com', Rol.FUNCIONARIO, cls.otra_delegacion, cls.cargo)

    def setUp(self):
        self.enterContext(patch('django.utils.timezone.localdate', return_value=HOY))
        self.client.force_login(self.funcionario)

    def solicitud(self, dias=0, **cambios):
        datos = dict(
            funcionario=self.funcionario, creador=self.funcionario, item=self.item,
            descripcion='Compromiso (dato ficticio)', contacto='Vecino Demo',
            fecha_limite=HOY + timedelta(days=dias))
        datos.update(cambios)
        return Solicitud.objects.create(**datos)

    def combinado(self, usuario=None, hasta_dias=7, **extras):
        if usuario is not None:
            self.client.force_login(usuario)
        parametros = {
            'seccion': 'tubo',
            'solicitud_urgencia': 'abiertas',
            'solicitud_desde': (HOY - timedelta(days=30)).isoformat(),
            'solicitud_hasta': (HOY + timedelta(days=hasta_dias)).isoformat(),
            'solicitud_funcionario': str(self.funcionario.pk),
            'cargo': '',
        }
        parametros.update(extras)
        return self.client.get(reverse('agenda:tubo'), parametros)

    def test_combinacion_existente_filtra_vencidas_y_por_vencer_propias(self):
        vencida = self.solicitud(-3, descripcion='Propia vencida')
        hoy = self.solicitud(0, descripcion='Propia vence hoy')
        cercana = self.solicitud(7, descripcion='Propia por vencer')
        self.solicitud(8, descripcion='Propia en plazo')
        self.solicitud(-2, estado='realizado', actividad=self.crear_actividad(),
                       descripcion='Propia realizada')
        self.solicitud(2, estado='retirado', descripcion='Propia retirada')
        self.solicitud(funcionario=self.companero, creador=self.companero, dias=-1,
                       descripcion='Compromiso de colega')
        self.solicitud(funcionario=self.ajeno, creador=self.ajeno,
                       item=self.item_otra_delegacion, dias=-1,
                       descripcion='Compromiso ajeno')
        respuesta = self.combinado()
        self.assertEqual(respuesta.status_code, 200)
        pagina = respuesta.context['seguimiento']['pagina']
        self.assertEqual(pagina.paginator.count, 3)
        self.assertEqual({s.pk for s in pagina}, {vencida.pk, hoy.pk, cercana.pk})
        self.assertNotContains(respuesta, 'Compromiso de colega')
        self.assertNotContains(respuesta, 'Compromiso ajeno')
        self.assertNotContains(respuesta, 'Propia en plazo')
        self.assertNotContains(respuesta, 'Propia realizada')
        self.assertNotContains(respuesta, 'Propia retirada')
        # Los filtros independientes anteriores conservan su semántica.
        self.assertEqual(self.client.get(reverse('agenda:tubo'),
                                         {'solicitud_urgencia': 'vencida'}).context[
                         'seguimiento']['total'], 2)
        self.assertEqual(self.client.get(reverse('agenda:tubo'),
                                         {'solicitud_urgencia': 'por_vencer'}).context[
                         'seguimiento']['total'], 2)

    def test_ventana_configurada_y_responsable_propio_sin_filas(self):
        regla = ReglaAlerta.objects.get(tipo='por_vencer')
        regla.dias_anticipacion = 2
        regla.save()
        dentro = self.solicitud(2, descripcion='Dentro de ventana')
        fuera = self.solicitud(3, descripcion='Fuera de ventana')
        respuesta = self.combinado(hasta_dias=2)
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual([s.pk for s in respuesta.context['seguimiento']['pagina']], [dentro.pk])
        self.assertNotContains(respuesta, fuera.descripcion)

        # Un funcionario sin compromisos propios puede usar su filtro propio: vacío, no 400.
        nuevo = crear_usuario('vacio.tubo@example.com', Rol.FUNCIONARIO,
                              self.delegacion, self.cargo)
        self.client.force_login(nuevo)
        vacio = self.client.get(reverse('agenda:tubo'), {
            'seccion': 'tubo', 'solicitud_urgencia': 'abiertas',
            'solicitud_desde': (HOY - timedelta(days=30)).isoformat(),
            'solicitud_hasta': (HOY + timedelta(days=2)).isoformat(),
            'solicitud_funcionario': str(nuevo.pk), 'cargo': '',
        })
        self.assertEqual(vacio.status_code, 200)
        self.assertEqual(vacio.context['seguimiento']['total'], 0)

        # Un responsable ajeno sigue rechazándose sin escrituras.
        antes = list(Solicitud.objects.order_by('pk').values())
        for usuario in (self.delegado, self.funcionario):
            self.client.force_login(usuario)
            invalido = self.client.get(reverse('agenda:tubo'), {
                'solicitud_funcionario': str(self.ajeno.pk),
            })
            self.assertEqual(invalido.status_code, 400)
        self.assertEqual(list(Solicitud.objects.order_by('pk').values()), antes)
