"""Ficha resumen del Coordinador: ruta nueva, alcance y datos canónicos (T1, S1–S6).

Contrato HTTP público de ``GET /agenda/delegaciones/<delegacion_id>/funcionarios/
<funcionario_id>/`` (nombre futuro ``agenda:ficha_coordinador``). Fase de pruebas:
la vista y la ruta todavía no existen en producción, así que cada prueba de esta
suite falla de forma intencional con una afirmación (200 esperado contra 404
actual), nunca con un error de importación: la ruta se construye de forma literal
y las claves de contexto se comprueban solo después de verificar el estado 200.

La ruta nueva es exclusiva del Coordinador; el legado ``agenda:funcionario_detalle``
mantiene su contrato para el Delegado (misma delegación 200, otra delegación 404).
"""
from datetime import date

from django.test import override_settings
from django.urls import reverse
from django.urls.exceptions import NoReverseMatch

from actividades.tests.base import BaseActividades, crear_asignacion, crear_usuario, imagen_png
from agenda import selectores
from cuentas.models import Ausencia, Usuario
from cuentas.validadores import Rol
from indicadores.models import MetaItem, Periodo
from organizacion.felicitaciones_reclamos import crear as crear_registro, registros_puntuables
from organizacion.models import FelicitacionReclamo

from . import test_portal as pruebas_base


def ruta_ficha(delegacion_id, funcionario_id):
    """Ruta literal de la ficha nueva; sin depender de la declaración en producción."""
    return f'/agenda/delegaciones/{delegacion_id}/funcionarios/{funcionario_id}/'


@override_settings(PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])
class FichaCoordinadorTests(BaseActividades):
    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        # La plantilla del cargo es distinta de la asignación personal: la ficha debe
        # leer la meta propia del funcionario, nunca la de la pauta compartida.
        MetaItem.objects.create(item=cls.item, periodo=cls.periodo, objetivo=7, peso=100)
        cls.asignacion = crear_asignacion(cls.funcionario, cls.item, objetivo=4)
        cls.ajeno = crear_usuario('ajeno.ficha@example.com', Rol.FUNCIONARIO,
                                  cls.otra_delegacion, cls.cargo)
        cls.asignacion_ajeno = crear_asignacion(cls.ajeno, cls.item_otra_delegacion, objetivo=2)
        # Ausencias del período del funcionario: 12 + 7 días hábiles ausentes de 66.
        for motivo, inicio, dias in ((Ausencia.Motivo.VACACIONES, date(2026, 10, 5), 16),
                                     (Ausencia.Motivo.LICENCIA_MEDICA, date(2026, 10, 21), 9)):
            Ausencia.objects.create(funcionario=cls.funcionario, motivo=motivo,
                                    fecha_inicio=inicio, dias=dias,
                                    registrado_por=cls.delegado)
        # Fuera del período: no cuenta ni en el listado ni en el prorrateo.
        Ausencia.objects.create(funcionario=cls.funcionario,
                                motivo=Ausencia.Motivo.DIA_LIBRE,
                                fecha_inicio=date(2027, 1, 4), dias=1,
                                registrado_por=cls.delegado)
        Ausencia.objects.create(funcionario=cls.ajeno, motivo=Ausencia.Motivo.DIA_LIBRE,
                                fecha_inicio=date(2026, 10, 15), dias=1,
                                registrado_por=cls.delegado_ajeno)

    def setUp(self):
        # Aprobada y confirmada: aporta al avance propio (1 de la meta).
        aprobada = self.crear_actividad()
        self.crear_evidencia(aprobada).aprobar(self.delegado)
        pruebas_base.confirmar_puntaje(aprobada, self.delegado)
        # En revisión, rechazada y sin evidencia: solo conteos, sin avance.
        self.crear_evidencia(self.crear_actividad())
        self.crear_evidencia(self.crear_actividad()).rechazar(self.delegado, 'No corresponde')
        self.crear_actividad()
        # El funcionario de la otra delegación con su propio avance confirmado.
        aprobada_ajena = self.crear_actividad(funcionario=self.ajeno,
                                              item=self.item_otra_delegacion)
        self.crear_evidencia(aprobada_ajena).aprobar(self.delegado_ajeno)
        pruebas_base.confirmar_puntaje(aprobada_ajena, self.delegado_ajeno)
        # La felicitación histórica sin respaldo se lista, pero no altera la puntuación.
        # Un reclamo fuera del período no se lista ni puntúa en el período.
        self.felicitacion = self.registro(self.delegado, 'felicitacion', date(2026, 10, 20),
                                          'Atención destacada', self.funcionario)
        self.reclamo = self.registro(self.delegado, 'reclamo', date(2026, 10, 22),
                                     'Mala atención', self.funcionario)
        self.registro(self.delegado, 'felicitacion', date(2026, 10, 23),
                      'Sin respaldo formal', self.funcionario, respaldo=False)
        self.registro(self.delegado, 'reclamo', date(2026, 9, 10),
                      'Fuera del período', self.funcionario)
        self.registro(self.delegado_ajeno, 'reclamo', date(2026, 10, 20),
                      'Reclamo ajeno', self.ajeno)

    def registro(self, autor, tipo, fecha, asunto, persona, respaldo=True):
        """Registro puntuable en la delegación del autor (crea usa su servicio)."""
        datos = {'tipo': tipo, 'fecha': fecha, 'asunto': asunto,
                 'descripcion': 'Detalle del registro (dato ficticio)',
                 'procedencia': 'Vecino', 'funcionario': str(persona.pk)}
        if tipo == FelicitacionReclamo.Tipo.RECLAMO:
            return crear_registro(autor, datos)
        if respaldo:
            return crear_registro(autor, datos, imagen_png('respaldo.png'))
        # Felicitación histórica sin respaldo formal: no puntúa.
        datos['funcionario'] = persona
        return FelicitacionReclamo.objects.create(
            **datos, delegacion=autor.delegacion, creado_por=autor, respaldo='')

    # ---------- ayudas ----------

    def ficha(self, delegacion, persona, **parametros):
        """GET a la ruta literal; exige 200 antes de leer el contexto."""
        self.client.force_login(self.coordinador)
        respuesta = self.client.get(ruta_ficha(delegacion.pk, persona.pk), parametros)
        self.assertEqual(
            respuesta.status_code, 200,
            'La ficha del Coordinador no respondió 200 (ruta agenda:ficha_coordinador '
            'o vista ficha_coordinador sin implementar todavía).')
        return respuesta

    def valor(self, respuesta, clave):
        self.assertIn(clave, respuesta.context,
                      f'La ficha debe exponer «{clave}» en su contexto de presentación.')
        return respuesta.context[clave]

    def claves_fila(self, entrada):
        self.assertEqual(set(entrada), {'fila', 'meta_base', 'ajustada'},
                         'Cada fila de filas_meta expone fila, meta_base y ajustada.')
        return entrada

    # ---------- ruta y permisos ----------

    def test_la_ruta_declarada_coincide_con_la_literal(self):
        esperada = ruta_ficha(self.delegacion.pk, self.funcionario.pk)
        try:
            resuelta = reverse('agenda:ficha_coordinador',
                               args=[self.delegacion.pk, self.funcionario.pk])
        except NoReverseMatch:
            self.fail('La ruta agenda:ficha_coordinador no está declarada en agenda.urls.')
        self.assertEqual(resuelta, esperada)

    def test_solo_el_coordinador_usa_la_ruta_nueva(self):
        ruta = ruta_ficha(self.delegacion.pk, self.funcionario.pk)
        for usuario in (self.delegado, self.delegado_ajeno, self.funcionario,
                        self.administrador):
            with self.subTest(rol=usuario.rol):
                self.client.force_login(usuario)
                respuesta = self.client.get(ruta)
                self.assertEqual(
                    respuesta.status_code, 403,
                    'La ruta nueva es exclusiva del Coordinador (T1).')
        self.client.logout()
        respuesta = self.client.get(ruta)
        self.assertEqual(respuesta.status_code, 302)
        self.assertTrue(respuesta['Location'].startswith(reverse('cuentas:login')),
                        'Sin sesión se exige el inicio de sesión estándar.')

    def test_post_rechazado_con_405(self):
        self.client.force_login(self.coordinador)
        respuesta = self.client.post(ruta_ficha(self.delegacion.pk, self.funcionario.pk))
        self.assertEqual(respuesta.status_code, 405,
                         'La ficha es de solo lectura: POST responde 405.')

    def test_funcionario_de_otra_delegacion_no_existe_en_la_ruta(self):
        """La delegación de la ruta acota la persona: un funcionario de otra no existe."""
        self.client.force_login(self.coordinador)
        respuesta = self.client.get(ruta_ficha(self.otra_delegacion.pk, self.funcionario.pk))
        self.assertEqual(respuesta.status_code, 404)

    def test_persona_desconocida_o_no_funcionario_responde_404(self):
        self.client.force_login(self.coordinador)
        inexistente = Usuario.objects.order_by('-pk').values_list('pk', flat=True).first() + 1
        casos = {
            'pk desconocido': inexistente,
            'rol delegado no es funcionario': self.delegado.pk,
            'rol coordinador no es funcionario': self.coordinador.pk,
        }
        for caso, funcionario_id in casos.items():
            with self.subTest(caso=caso):
                respuesta = self.client.get(ruta_ficha(self.delegacion.pk, funcionario_id))
                self.assertEqual(respuesta.status_code, 404)

    def test_coordinador_consulta_cualquier_delegacion(self):
        for delegacion, persona in ((self.delegacion, self.funcionario),
                                    (self.otra_delegacion, self.ajeno)):
            with self.subTest(delegacion=delegacion.nombre):
                respuesta = self.ficha(delegacion, persona)
                self.assertEqual(self.valor(respuesta, 'persona'), persona)
                self.assertEqual(self.valor(respuesta, 'delegacion'), delegacion)

    # ---------- período ----------

    def test_parametro_de_periodo_invalido_responde_400(self):
        self.client.force_login(self.coordinador)
        ruta = ruta_ficha(self.delegacion.pk, self.funcionario.pk)
        self.assertEqual(self.client.get(ruta, {'periodo': 'lateral'}).status_code, 400)
        incompatibles = Periodo.objects.create(
            nombre='Fechas invertidas', fecha_inicio=date(2027, 3, 1),
            fecha_fin=date(2027, 2, 1), abierto=False)
        respuesta = self.client.get(ruta, {'periodo': str(incompatibles.pk)})
        self.assertEqual(respuesta.status_code, 400)

    def test_periodo_desconocido_responde_404(self):
        self.client.force_login(self.coordinador)
        respuesta = self.client.get(ruta_ficha(self.delegacion.pk, self.funcionario.pk),
                                    {'periodo': str(self.periodo.pk + 1000)})
        self.assertEqual(respuesta.status_code, 404)

    def test_periodo_abierto_solapado_responde_400(self):
        Periodo.objects.create(nombre='Solapado', fecha_inicio=date(2026, 12, 1),
                               fecha_fin=date(2027, 1, 31), abierto=False)
        self.client.force_login(self.coordinador)
        respuesta = self.client.get(ruta_ficha(self.delegacion.pk, self.funcionario.pk))
        self.assertEqual(respuesta.status_code, 400,
                         'El período abierto con fechas solapadas se rechaza como el resto.')

    def test_dos_periodos_abiertos_responden_400(self):
        Periodo.objects.create(nombre='Otro abierto', fecha_inicio=date(2027, 1, 1),
                               fecha_fin=date(2027, 3, 31), abierto=True)
        self.client.force_login(self.coordinador)
        respuesta = self.client.get(ruta_ficha(self.delegacion.pk, self.funcionario.pk))
        self.assertEqual(respuesta.status_code, 400)

    def test_periodo_elegido_y_selector_estandar(self):
        cerrado = Periodo.objects.create(nombre='Cerrado demo',
                                              fecha_inicio=date(2026, 7, 1),
                                              fecha_fin=date(2026, 9, 30), abierto=False)
        respuesta = self.ficha(self.delegacion, self.funcionario, periodo=cerrado.pk)
        self.assertEqual(self.valor(respuesta, 'periodo'), cerrado)
        self.assertIn(cerrado, self.valor(respuesta, 'periodos'))
        self.assertIn(self.periodo, self.valor(respuesta, 'periodos'))
        # Período sin datos: estado vacío canónico (S4: sin pauta no es 0 %).
        self.assertEqual(self.valor(respuesta, 'filas_meta'), [])
        self.assertEqual(self.valor(respuesta, 'dias_ausencia'), 0)
        self.assertEqual(self.valor(respuesta, 'ausencias_periodo'), [])
        self.assertFalse(self.valor(respuesta, 'ajuste_metas'))
        esperado = selectores.perfil(self.funcionario, cerrado)
        self.assertEqual(self.valor(respuesta, 'conteos'), esperado['conteos'])
        self.assertEqual(self.valor(respuesta, 'reconocimiento'), esperado['reconocimiento'])

    # ---------- datos canónicos del período ----------

    def test_datos_numericos_del_periodo_abierto(self):
        respuesta = self.ficha(self.delegacion, self.funcionario)
        esperado = selectores.perfil(self.funcionario, self.periodo)
        filas = self.valor(respuesta, 'filas_meta')
        self.assertEqual(len(filas), 1)
        entrada = self.claves_fila(filas[0])
        self.assertEqual(entrada['fila'], esperado['filas'][0])
        # La meta base es la asignación personal (4), no la plantilla del cargo (7);
        # la ajustada es la prorrateada por los días hábiles ausentes del período (3).
        self.assertEqual(entrada['meta_base'], self.asignacion.objetivo)
        self.assertEqual(entrada['meta_base'], 4)
        self.assertEqual(entrada['ajustada'], entrada['fila'].meta)
        self.assertEqual(entrada['ajustada'], 3)
        self.assertEqual(entrada['fila'].avance, 1)
        self.assertEqual(self.valor(respuesta, 'conteos'), esperado['conteos'])
        self.assertEqual(self.valor(respuesta, 'conteos'),
                         {'total': 4, 'aprobadas': 1, 'pendientes': 1,
                          'rechazadas': 1, 'sin_evidencia': 1})
        self.assertEqual(self.valor(respuesta, 'reconocimiento'), esperado['reconocimiento'])
        if 'cumplimiento_cargo' in respuesta.context:
            self.assertEqual(respuesta.context['cumplimiento_cargo'], esperado['total'])

    def test_alcance_de_los_datos_entre_delegaciones(self):
        """Cada ficha solo muestra los registros de su propia persona y delegación."""
        propia = self.ficha(self.delegacion, self.funcionario)
        ajena = self.ficha(self.otra_delegacion, self.ajeno)
        esperado_propio = selectores.perfil(self.funcionario, self.periodo)
        esperado_ajeno = selectores.perfil(self.ajeno, self.periodo)
        self.assertEqual(self.valor(propia, 'conteos'), esperado_propio['conteos'])
        self.assertEqual(self.valor(ajena, 'conteos'), esperado_ajeno['conteos'])
        self.assertEqual(self.valor(ajena, 'conteos')['total'], 1)
        self.assertEqual(self.claves_fila(self.valor(ajena, 'filas_meta')[0])['meta_base'],
                         self.asignacion_ajeno.objetivo)
        self.assertEqual(self.valor(ajena, 'reconocimiento'), esperado_ajeno['reconocimiento'])
        self.assertNotEqual(self.valor(propia, 'persona'), self.ajeno)

    def test_ausencias_del_periodo(self):
        respuesta = self.ficha(self.delegacion, self.funcionario)
        ausencias = self.valor(respuesta, 'ausencias_periodo')
        recibidas = set()
        for entrada in ausencias:
            self.assertEqual(set(entrada), {'tipo', 'inicio', 'fin', 'dias_habiles'},
                             'Cada ausencia expone tipo, inicio, fin y días hábiles.')
            recibidas.add((entrada['tipo'], entrada['inicio'], entrada['fin'],
                           entrada['dias_habiles']))
        self.assertEqual(recibidas, {
            ('vacaciones', date(2026, 10, 5), date(2026, 10, 20), 12),
            ('licencia_medica', date(2026, 10, 21), date(2026, 10, 29), 7),
        })
        self.assertEqual(self.valor(respuesta, 'dias_ausencia'), 19)
        self.assertTrue(self.valor(respuesta, 'ajuste_metas'),
                        'Con ausencias hábiles el ajuste proporcional está aplicado.')
        # El funcionario ajeno conserva su propio registro (alcance por persona).
        ajena = self.ficha(self.otra_delegacion, self.ajeno)
        recibidas_ajenas = {(e['tipo'], e['inicio'], e['fin'], e['dias_habiles'])
                            for e in self.valor(ajena, 'ausencias_periodo')}
        self.assertEqual(recibidas_ajenas,
                         {('dia_libre', date(2026, 10, 15), date(2026, 10, 15), 1)})
        self.assertEqual(self.valor(ajena, 'dias_ausencia'), 1)

    def test_registros_de_reconocimiento_del_periodo(self):
        respuesta = self.ficha(self.delegacion, self.funcionario)
        registros = self.valor(respuesta, 'registros_reconocimiento')
        self.assertEqual([(r['fecha'], r['get_tipo_display'], r['asunto']) for r in registros], [
            (date(2026, 10, 23), 'Felicitación', 'Sin respaldo formal'),
            (date(2026, 10, 22), 'Reclamo', 'Mala atención'),
            (date(2026, 10, 20), 'Felicitación', 'Atención destacada'),
        ])
        puntuables = registros_puntuables(self.periodo).filter(
            funcionario=self.funcionario, delegacion_id=self.delegacion.pk)
        self.assertEqual([r['asunto'] for r in registros if r['puntua']],
                         list(puntuables.values_list('asunto', flat=True)))
        self.assertEqual(self.valor(respuesta, 'reconocimiento')['felicitaciones'], 1)
        self.assertContains(respuesta, 'Sin respaldo formal')
        self.assertContains(respuesta, 'No puntúa', count=1)

    # ---------- contrato del legado sin cambios ----------

    def test_legado_del_delegado_se_mantiene(self):
        """``agenda:funcionario_detalle`` sigue siendo del Delegado y de su delegación."""
        self.client.force_login(self.delegado)
        respuesta = self.client.get(reverse('agenda:funcionario_detalle',
                                            args=[self.funcionario.pk]))
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta.context['persona'], self.funcionario)
        # Otra delegación: fuera del alcance, 404.
        self.client.force_login(self.delegado_ajeno)
        self.assertEqual(
            self.client.get(reverse('agenda:funcionario_detalle',
                                    args=[self.funcionario.pk])).status_code, 404)
        self.assertEqual(
            self.client.get(reverse('agenda:funcionario_detalle',
                                    args=[self.ajeno.pk])).status_code, 200)
        # El legado no abre su alcance: el Coordinador sigue recibiendo 403 allí.
        self.client.force_login(self.coordinador)
        self.assertEqual(
            self.client.get(reverse('agenda:funcionario_detalle',
                                    args=[self.funcionario.pk])).status_code, 403)
