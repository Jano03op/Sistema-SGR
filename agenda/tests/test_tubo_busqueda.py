"""Búsqueda al escribir y rango de plazo del Tubo, para todos los roles con acceso."""
from datetime import timedelta
from unittest.mock import patch

from django.urls import reverse

from actividades.models import Solicitud
from actividades.tests.base import BaseActividades, HOY


class TuboBusquedaTests(BaseActividades):
    def setUp(self):
        self.enterContext(patch('django.utils.timezone.localdate', return_value=HOY))
        self.cercana = self.solicitud(2, descripcion='Poda de árboles', contacto='Marta Rojas',
                                      telefono='+56911112222')
        self.lejana = self.solicitud(30, descripcion='Entrega de cajas', contacto='Luis Soto',
                                     telefono='+56933334444')

    def solicitud(self, dias, **cambios):
        datos = dict(funcionario=self.funcionario, creador=self.funcionario, item=self.item,
                     fecha_limite=HOY + timedelta(days=dias))
        datos.update(cambios)
        return Solicitud.objects.create(**datos)

    def tubo(self, usuario, **params):
        self.client.force_login(usuario)
        return self.client.get(reverse('agenda:tubo'), params)

    def codigos(self, respuesta):
        seguimiento = respuesta.context['seguimiento']
        return {s.codigo for s in seguimiento['pagina']}

    def test_busca_por_codigo_solicitante_telefono_y_responsable(self):
        for termino, esperada in [(self.cercana.codigo, self.cercana), ('marta', self.cercana),
                                  ('+56933334444', self.lejana),
                                  (self.funcionario.first_name, None)]:
            with self.subTest(termino=termino):
                respuesta = self.tubo(self.delegado, solicitud_busqueda=termino)
                self.assertEqual(respuesta.status_code, 200)
                if esperada is None:
                    self.assertEqual(self.codigos(respuesta), {self.cercana.codigo, self.lejana.codigo})
                else:
                    self.assertEqual(self.codigos(respuesta), {esperada.codigo})

    def test_los_roles_globales_tambien_buscan(self):
        for usuario in (self.coordinador, self.administrador):
            with self.subTest(rol=usuario.rol):
                respuesta = self.tubo(usuario, solicitud_busqueda='cajas')
                self.assertEqual(respuesta.status_code, 200)
                self.assertEqual(self.codigos(respuesta), {self.lejana.codigo})
                self.assertContains(respuesta, 'data-busqueda-dinamica')

    def test_rango_de_plazo_filtra_por_fecha_limite(self):
        desde = (HOY + timedelta(days=10)).isoformat()
        hasta = (HOY + timedelta(days=40)).isoformat()
        for usuario in (self.funcionario, self.delegado, self.administrador):
            with self.subTest(rol=usuario.rol):
                respuesta = self.tubo(usuario, solicitud_desde=desde, solicitud_hasta=hasta)
                self.assertEqual(self.codigos(respuesta), {self.lejana.codigo})
                self.assertContains(respuesta, f'value="{desde}"')
        respuesta = self.tubo(self.delegado, solicitud_hasta=(HOY + timedelta(days=5)).isoformat())
        self.assertEqual(self.codigos(respuesta), {self.cercana.codigo})

    def test_fechas_invalidas_se_rechazan_sin_cambiar_datos(self):
        for params in ({'solicitud_desde': 'ayer'}, {'solicitud_hasta': '2026-13-45'},
                       {'solicitud_desde': '2026-12-31', 'solicitud_hasta': '2026-01-01'}):
            with self.subTest(params=params):
                self.assertEqual(self.tubo(self.delegado, **params).status_code, 400)
        self.assertEqual(Solicitud.objects.count(), 2)

    def test_la_tarjeta_principal_indica_si_hay_filtros(self):
        sin = self.tubo(self.delegado).content.decode()
        con = self.tubo(self.delegado, solicitud_busqueda='cajas').content.decode()
        self.assertIn('Sin filtros', sin)
        self.assertNotIn('Con filtros', sin)
        self.assertIn('Con filtros', con)
