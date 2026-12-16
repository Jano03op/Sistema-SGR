"""Contrato HTTP de ``agenda:perfil`` como ficha compartida del propio Funcionario.

La vista conserva sus claves legadas (``filas``, ``total``, ``conteos``,
``reconocimiento``), añade el mismo payload canónico de la ficha resumen
—incluidas ausencias del período, meta base y últimos registros— y mantiene el
manejo explícito del período (activo, cerrado o inválido) sin escribir datos.
"""
from datetime import date
from unittest.mock import patch

from django.test import override_settings
from django.urls import reverse

from actividades.models import Actividad, CorreccionActividad, CupoDiario, Evidencia, Solicitud
from actividades.tests.base import HOY, BaseActividades, crear_asignacion, crear_usuario, imagen_png
from agenda import ficha_coordinador, selectores
from agenda.tests.test_portal import confirmar_puntaje
from cuentas.models import Ausencia
from cuentas.validadores import Rol
from indicadores.models import Periodo
from organizacion.felicitaciones_reclamos import crear as crear_registro


@override_settings(PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])
class PerfilFuncionarioTests(BaseActividades):
    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.companero = crear_usuario(
            'companero.perfil@example.com', Rol.FUNCIONARIO, cls.delegacion, cls.cargo)
        cls.ajeno = crear_usuario(
            'ajeno.perfil@example.com', Rol.FUNCIONARIO, cls.otra_delegacion, cls.cargo)
        crear_asignacion(cls.funcionario, cls.item, objetivo=4)
        crear_asignacion(cls.companero, cls.item, objetivo=4)
        cls.ausencia = Ausencia.objects.create(
            funcionario=cls.funcionario, motivo=Ausencia.Motivo.LICENCIA_MEDICA,
            fecha_inicio=date(2026, 10, 5), dias=28, registrado_por=cls.delegado)
        cls.ajena_ausencia = Ausencia.objects.create(
            funcionario=cls.companero, motivo=Ausencia.Motivo.VACACIONES,
            fecha_inicio=date(2026, 10, 5), dias=5, registrado_por=cls.delegado)
        cls.registro = crear_registro(cls.delegado, {
            'tipo': 'felicitacion', 'fecha': date(2026, 10, 20),
            'asunto': 'Atención ejemplar', 'descripcion': 'Detalle',
            'procedencia': 'Vecino', 'funcionario': str(cls.funcionario.pk),
        }, imagen_png('respaldo.png'))
        cls.registro_ajeno = crear_registro(cls.delegado, {
            'tipo': 'reclamo', 'fecha': date(2026, 10, 21),
            'asunto': 'Reclamo de colega', 'descripcion': 'Detalle',
            'procedencia': 'Vecino', 'funcionario': str(cls.companero.pk),
        })

    def setUp(self):
        self.enterContext(patch('django.utils.timezone.localdate', return_value=HOY))
        self.client.force_login(self.funcionario)

    def abrir(self, usuario=None, ruta='agenda:perfil', **parametros):
        if usuario is not None:
            self.client.force_login(usuario)
        return self.client.get(reverse(ruta), parametros)

    def estado(self):
        modelos = (Actividad, Evidencia, Solicitud, CupoDiario, CorreccionActividad, Ausencia)
        return [list(modelo.objects.order_by('pk').values()) for modelo in modelos]

    def test_perfil_expone_la_misma_ficha_canonica_y_conserva_claves_legadas(self):
        aprobada = self.crear_evidencia(self.crear_actividad())
        aprobada.aprobar(self.delegado)
        confirmar_puntaje(aprobada.actividad, self.delegado)
        self.crear_evidencia(self.crear_actividad())
        self.crear_evidencia(self.crear_actividad()).rechazar(self.delegado, 'Revisar')
        self.crear_actividad()
        antes = self.estado()
        respuesta = self.abrir()
        self.assertEqual(respuesta.status_code, 200)
        ficha = ficha_coordinador.ficha(self.funcionario, self.periodo, actor=self.funcionario)
        for clave in ('persona', 'delegacion', 'filas', 'filas_meta', 'total', 'conteos',
                      'reconocimiento', 'cumplimiento_cargo', 'ausencias_periodo',
                      'dias_ausencia', 'ajuste_metas', 'registros_reconocimiento',
                      'motivos_ausencia', 'ver_ausencias', 'ver_registros'):
            with self.subTest(clave=clave):
                self.assertIn(clave, respuesta.context)
                self.assertEqual(respuesta.context[clave], ficha[clave])
        # Claves legadas equivalentes al selector canónico del portal.
        legado = selectores.perfil(self.funcionario, self.periodo)
        for clave in ('filas', 'total', 'reconocimiento', 'conteos'):
            self.assertEqual(respuesta.context[clave], legado[clave])
        # Meta base personal, ajuste por ausencia y ausencias del período.
        self.assertEqual(len(respuesta.context['filas_meta']), 1)
        entrada = respuesta.context['filas_meta'][0]
        self.assertEqual(set(entrada), {'fila', 'meta_base', 'ajustada'})
        self.assertEqual(entrada['meta_base'], 4)
        self.assertEqual(entrada['fila'].meta, 3)
        self.assertEqual(entrada['fila'].avance, 1)
        self.assertEqual(respuesta.context['ausencias_periodo'], [
            {'tipo': 'licencia_medica', 'inicio': date(2026, 10, 5),
             'fin': date(2026, 11, 1), 'dias_habiles': 20}])
        self.assertEqual(respuesta.context['dias_ausencia'], 20)
        self.assertTrue(respuesta.context['ajuste_metas'])
        # Últimos registros visibles del período y motivo canónico.
        self.assertEqual(len(respuesta.context['registros_reconocimiento']), 1)
        registro = respuesta.context['registros_reconocimiento'][0]
        self.assertEqual(registro['asunto'], 'Atención ejemplar')
        self.assertEqual(registro['get_tipo_display'], 'Felicitación')
        self.assertEqual(respuesta.context['motivos_ausencia']['licencia_medica'],
                         'Licencia médica')
        # GET idéntico repetido no escribe.
        segunda = self.abrir()
        self.assertEqual(segunda.context['filas_meta'], respuesta.context['filas_meta'])
        self.assertEqual(self.estado(), antes)

    def test_perfil_no_expone_ausencias_ni_registros_de_otras_personas(self):
        respuesta = self.abrir()
        self.assertEqual([a['inicio'] for a in respuesta.context['ausencias_periodo']],
                         [date(2026, 10, 5)])
        self.assertNotContains(respuesta, 'Reclamo de colega')
        self.assertNotContains(respuesta, self.ajena_ausencia.get_motivo_display())
        self.assertEqual([r['asunto'] for r in respuesta.context['registros_reconocimiento']],
                         ['Atención ejemplar'])

    def test_periodo_explicito_cerrado_y_sin_periodo_abierto_conserva_reglas(self):
        cerrado = Periodo.objects.create(
            nombre='Septiembre demo', fecha_inicio=date(2026, 9, 1),
            fecha_fin=date(2026, 9, 30), abierto=False)
        crear_asignacion(self.funcionario, self.item, periodo=cerrado, objetivo=6,
                         peso=100)
        Ausencia.objects.create(
            funcionario=self.funcionario, motivo=Ausencia.Motivo.DIA_LIBRE,
            fecha_inicio=date(2026, 9, 7), dias=1, registrado_por=self.delegado)
        explicito = self.abrir(periodo=cerrado.pk)
        self.assertEqual(explicito.status_code, 200)
        self.assertEqual(explicito.context['periodo'], cerrado)
        fila, = explicito.context['filas_meta']
        self.assertEqual(fila['meta_base'], 6)
        self.assertEqual(fila['fila'].meta, 6)
        self.assertEqual(explicito.context['ausencias_periodo'], [
            {'tipo': 'dia_libre', 'inicio': date(2026, 9, 7),
             'fin': date(2026, 9, 7), 'dias_habiles': 1}])
        self.assertContains(explicito, cerrado.fecha_inicio.strftime('%d-%m-%Y'))

        # Período inválido o inexistente mantiene 400/404 del selector de período.
        self.assertEqual(self.abrir(periodo='lateral').status_code, 400)
        self.assertEqual(self.abrir(periodo=str(cerrado.pk + 1000)).status_code, 404)

        # Sin período abierto, el inicio de perfil no rompe ni inventa avance.
        Periodo.objects.update(abierto=False)
        sin_abierto = self.abrir()
        self.assertEqual(sin_abierto.status_code, 200)
        self.assertIsNone(sin_abierto.context['periodo'])
        self.assertEqual(sin_abierto.context['total'], 0)
        self.assertEqual(sin_abierto.context['filas'], [])
        self.assertContains(sin_abierto, 'No hay un período abierto')
