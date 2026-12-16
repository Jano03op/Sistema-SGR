"""Filtros aditivos de Mis actividades: estado, período y búsqueda por código.

Los filtros nuevos son opt-in: sin parámetros se conserva el listado completo
propio, la búsqueda por código y la paginación. Con parámetros, el alcance
sigue limitado a las actividades del propio Funcionario y los valores se
validan sin ampliar acceso ni modificar datos.
"""
from datetime import date
from unittest.mock import patch

from django.test import override_settings
from django.urls import reverse

from actividades.models import Actividad, CorreccionActividad, CupoDiario, Evidencia, Solicitud
from actividades.tests.base import HOY, BaseActividades, crear_usuario, imagen_png
from cuentas.validadores import Rol
from indicadores.models import Periodo


@override_settings(PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])
class MisActividadesFiltrosTests(BaseActividades):
    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.companero = crear_usuario(
            'companero.filtros@example.com', Rol.FUNCIONARIO, cls.delegacion, cls.cargo)
        cls.ajeno = crear_usuario(
            'ajeno.filtros@example.com', Rol.FUNCIONARIO, cls.otra_delegacion, cls.cargo)

    def setUp(self):
        self.enterContext(patch('django.utils.timezone.localdate', return_value=HOY))
        self.client.force_login(self.funcionario)

    def abrir(self, **parametros):
        return self.client.get(reverse('actividades:mis_actividades'), parametros)

    def estado(self):
        modelos = (Actividad, Evidencia, Solicitud, CupoDiario, CorreccionActividad)
        return [list(modelo.objects.order_by('pk').values()) for modelo in modelos]

    def rechazada(self, delegado=None, **cambios):
        evidencia = self.crear_evidencia(self.crear_actividad(**cambios))
        evidencia.rechazar(delegado or self.delegado, 'Foto borrosa')
        return evidencia

    def test_sin_filtros_conserva_todo_el_listado_y_codigo_pagina(self):
        propias = [self.crear_actividad(descripcion=f'Propia {n}') for n in range(3)]
        self.rechazada(descripcion='Rechazada centinela')
        ajena = self.crear_actividad(funcionario=self.companero, descripcion='Colega centinela')
        antes = self.estado()
        listado = self.abrir()
        self.assertEqual(listado.status_code, 200)
        self.assertEqual(listado.context['actividades'].paginator.count, 4)
        self.assertEqual(listado.context['codigo'], '')
        self.assertEqual(listado.context['estado'], '')
        self.assertIsNone(listado.context['periodo_filtro'])
        self.assertNotContains(listado, 'Colega centinela')
        # Búsqueda por código conserva su contrato y limpia con el enlace legado.
        con_codigo = self.abrir(codigo='  ' + propias[0].codigo.lower() + '  ')
        self.assertEqual(con_codigo.status_code, 200)
        self.assertEqual(con_codigo.context['actividades'].paginator.count, 1)
        self.assertEqual(con_codigo.context['codigo'], propias[0].codigo)
        self.assertContains(con_codigo,
                            f'href="{reverse("actividades:mis_actividades")}">Limpiar búsqueda</a>')
        self.assertNotContains(con_codigo, ajena.codigo)
        self.assertEqual(self.estado(), antes)

    def test_estado_y_periodo_filtran_solo_filas_propias_y_son_combinables(self):
        anterior = Periodo.objects.create(
            nombre='Anterior filtros', fecha_inicio=date(2026, 7, 1),
            fecha_fin=date(2026, 9, 30), abierto=False)
        rechazada_actual = self.rechazada(descripcion='Rechazada actual')
        rechazada_anterior = self.rechazada(descripcion='Rechazada anterior')
        Actividad.objects.filter(pk=rechazada_anterior.actividad_id).update(
            fecha=date(2026, 9, 30))
        pendiente = self.crear_evidencia(self.crear_actividad(descripcion='Pendiente actual'))
        sin_evidencia = self.crear_actividad(descripcion='Sin evidencia actual')
        aprobada = self.crear_evidencia(self.crear_actividad(descripcion='Aprobada actual'))
        aprobada.aprobar(self.delegado)
        colega = self.rechazada(funcionario=self.companero, descripcion='Colega rechazada')
        ajeno = self.rechazada(delegado=self.delegado_ajeno, funcionario=self.ajeno,
                               item=self.item_otra_delegacion, descripcion='Ajena rechazada')
        antes = self.estado()

        def ids(**parametros):
            respuesta = self.abrir(**parametros)
            self.assertEqual(respuesta.status_code, 200)
            return {a.pk for a in respuesta.context['actividades']}

        self.assertEqual(ids(estado='rechazada'), {
            rechazada_actual.actividad_id, rechazada_anterior.actividad_id})
        self.assertEqual(ids(estado='rechazada', periodo=self.periodo.pk),
                         {rechazada_actual.actividad_id})
        self.assertEqual(ids(estado='rechazada', periodo=anterior.pk),
                         {rechazada_anterior.actividad_id})
        self.assertEqual(ids(estado='pendiente', periodo=self.periodo.pk),
                         {pendiente.actividad_id})
        self.assertEqual(ids(estado='sin_evidencia', periodo=self.periodo.pk),
                         {sin_evidencia.pk})
        self.assertEqual(ids(estado='aprobada', periodo=self.periodo.pk),
                         {aprobada.actividad_id})
        # Filtros combinables con código y nunca amplían a otras personas.
        combinada = self.abrir(codigo=rechazada_actual.actividad.codigo,
                               estado='rechazada', periodo=self.periodo.pk)
        self.assertEqual(combinada.status_code, 200)
        self.assertEqual(combinada.context['actividades'].paginator.count, 1)
        self.assertEqual(combinada.context['codigo'], rechazada_actual.actividad.codigo)
        self.assertEqual(combinada.context['estado'], 'rechazada')
        self.assertEqual(combinada.context['periodo_filtro'], self.periodo)
        self.assertNotContains(combinada, colega.actividad.descripcion)
        self.assertNotContains(combinada, ajeno.actividad.descripcion)
        self.assertEqual(self.estado(), antes)

    def test_paginacion_conserva_filtros_nuevos_y_el_alcance_propio(self):
        for indice in range(21):
            self.crear_actividad(descripcion=f'Sin evidencia {indice:02d}')
        self.rechazada(descripcion='Rechazada única')
        self.crear_actividad(funcionario=self.companero, descripcion='Colega sin evidencia')
        primera = self.abrir(estado='sin_evidencia', periodo=self.periodo.pk)
        self.assertEqual(primera.status_code, 200)
        self.assertEqual(primera.context['actividades'].paginator.count, 21)
        self.assertEqual(len(primera.context['actividades']), 20)
        self.assertContains(primera, 'estado=sin_evidencia')
        self.assertContains(primera, f'periodo={self.periodo.pk}')
        self.assertContains(primera, 'pagina=2')
        segunda = self.abrir(estado='sin_evidencia', periodo=self.periodo.pk, pagina=2)
        self.assertEqual(segunda.context['actividades'].paginator.count, 21)
        self.assertEqual(len(segunda.context['actividades']), 1)
        self.assertNotContains(primera, 'Colega sin evidencia')
        self.assertNotContains(primera, 'Rechazada única')

    def test_filtros_invalidos_responden_400_sin_filtrar_ni_mutar(self):
        propia = self.rechazada(descripcion='Propia protegida')
        antes = self.estado()
        for parametros in ({'estado': 'inventado'},
                           {'estado': 'rechazada', 'periodo': 'abc'},
                           {'estado': 'rechazada', 'periodo': '0'},
                           {'periodo': '-1'}):
            with self.subTest(parametros=parametros):
                respuesta = self.abrir(**parametros)
                self.assertEqual(respuesta.status_code, 400)
                self.assertNotContains(respuesta, propia.actividad.descripcion,
                                       status_code=400)
        desconocido = self.abrir(periodo=str(self.periodo.pk + 1000))
        self.assertEqual(desconocido.status_code, 404)
        self.assertEqual(self.estado(), antes)

    def test_chip_y_limpiar_filtros_visibles_conservan_codigo(self):
        rechazada = self.rechazada(descripcion='Con chip')
        respuesta = self.abrir(estado='rechazada', periodo=self.periodo.pk,
                               codigo=rechazada.actividad.codigo)
        self.assertEqual(respuesta.status_code, 200)
        contenido = respuesta.content.decode()
        self.assertIn('value="rechazada" selected', contenido)
        self.assertIn(f'value="{self.periodo.pk}" selected', contenido)
        self.assertIn('Estado: Rechazada', contenido)
        self.assertIn(f'Período: {self.periodo.nombre}', contenido)
        self.assertContains(respuesta,
                            f'href="{reverse("actividades:mis_actividades")}">Limpiar filtros</a>')
        # El POST histórico sin filtros sigue respondiendo 200 como antes.
        self.assertEqual(self.client.post(reverse('actividades:mis_actividades'),
                                          {'codigo': 'inexistente'}).status_code, 200)
