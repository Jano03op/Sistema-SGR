"""Contrato público de la ficha del funcionario para el Delegado (T1, S1/S2/S3/S5).

La vista legada ``GET /agenda/delegado/funcionario/<pk>/`` (``agenda:funcionario_detalle``)
debe pasar a exponer el mismo contexto compartido de solo lectura que la Ficha resumen
del Coordinador (``agenda.ficha_coordinador.ficha``), adaptando solo el rol, sin tocar
su guardia: sigue siendo exclusiva del Delegado de la misma delegación, de solo
lectura (GET) y el resto de los alcances responde igual que hoy.

Fase RED (solo pruebas): el contexto compartido todavía no se publica, de modo que las
afirmaciones fallan con un mensaje claro (clave ausente frente a valor esperado) y nunca
con un error de importación o de fixture: el escenario canónico se reutiliza de
``FichaResumenBase`` (``test_ficha_coordinador_ui``) y las comprobaciones de contexto se
hacen solo tras verificar el estado esperado. Los casos de preservación (guardia,
métodos, alcance y cuenta sin sesión válida) ya deben pasar hoy.

La desactivación de la delegación se aplica por prueba (``QuerySet.update``) para no
contaminar el resto del escenario; el perfil legado sigue respondiendo 200, pero la
ruta dedicada de reconocimiento (``organizacion:felicitacion_reclamo_list``) niega el
detalle y la ficha no debe exponer registros detallados en ese estado.
"""
from datetime import date

from django.test import override_settings
from django.urls import reverse

from actividades.tests.base import crear_asignacion, crear_usuario

from agenda import selectores
from cuentas.validadores import Rol
from organizacion.models import Delegacion

from .test_ficha_coordinador_ui import FichaResumenBase

RUTA_COORDINADOR = '/agenda/delegaciones/{delegacion}/funcionarios/{funcionario}/'

# Contexto compartido canónico de ``ficha(persona, periodo)`` que la ficha del
# Delegado debe exponer además de su contexto legado (``filas``, ``total``, ...).
CLAVES_COMPARTIDAS = ('persona', 'delegacion', 'periodo', 'filas_meta', 'conteos',
                      'reconocimiento', 'cumplimiento_cargo', 'ausencias_periodo',
                      'dias_ausencia', 'ajuste_metas', 'registros_reconocimiento')
CLAVES_LEGADO = ('filas', 'total', 'reconocimiento', 'conteos')


class ContextoFicha:
    """Afirmación de presencia con mensaje propio: la RED nombra la clave faltante
    sin volcar el contexto completo de la respuesta."""

    def exponer(self, respuesta, clave, mensaje):
        self.assertTrue(clave in respuesta.context, mensaje)


@override_settings(PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])
class GuardiaLegadaTests(ContextoFicha, FichaResumenBase):
    """Preservación del contrato actual: roles, métodos, alcance y cuenta sin sesión."""

    def abrir(self, usuario, pk=None):
        self.client.force_login(usuario)
        return self.client.get(reverse('agenda:funcionario_detalle',
                                       args=[pk if pk is not None else self.funcionario.pk]))

    def test_solo_el_delegado_de_la_misma_delegacion_abre_la_ficha(self):
        self.assertEqual(self.abrir(self.delegado).status_code, 200)
        # Otros roles no usan la pantalla del Delegado (guardia sin cambios: 403).
        for usuario in (self.coordinador, self.funcionario, self.administrador):
            with self.subTest(rol=usuario.rol):
                self.assertEqual(self.abrir(usuario).status_code, 403)
        # Un Delegado de otra delegación no abre personas ajenas (404) y las suyas sí.
        self.assertEqual(self.abrir(self.delegado_ajeno).status_code, 404)
        ajeno = crear_usuario('funcionario.b@example.com', Rol.FUNCIONARIO,
                              self.otra_delegacion, self.cargo)
        crear_asignacion(ajeno, self.item_otra_delegacion, objetivo=2)
        self.assertEqual(self.abrir(self.delegado_ajeno, ajeno.pk).status_code, 200)

    def test_persona_desconocida_o_de_otro_rol_no_existe(self):
        """La ficha solo abre Funcionarios de la delegación del Delegado (404 sin causa)."""
        with self.subTest('pk desconocido'):
            respuesta = self.abrir(self.delegado, self.funcionario.pk + 1000)
            self.assertEqual(respuesta.status_code, 404)
        with self.subTest('rol delegado no es funcionario'):
            self.assertEqual(self.abrir(self.delegado, self.delegado.pk).status_code, 404)
        with self.subTest('rol coordinador no es funcionario'):
            self.assertEqual(self.abrir(self.delegado, self.coordinador.pk).status_code, 404)

    def test_post_rechazado_con_405(self):
        self.client.force_login(self.delegado)
        respuesta = self.client.post(reverse('agenda:funcionario_detalle',
                                             args=[self.funcionario.pk]))
        self.assertEqual(respuesta.status_code, 405,
                         'La ficha es de solo lectura: POST responde 405.')

    def test_cuenta_sin_sesion_valida_reenvia_al_login(self):
        """Una cuenta inactiva no consulta la ficha: la sesión se limpia y se exige login."""
        self.client.force_login(self.delegado)
        self.delegado.is_active = False
        self.delegado.save(update_fields=['is_active'])
        respuesta = self.client.get(reverse('agenda:funcionario_detalle',
                                            args=[self.funcionario.pk]))
        self.assertEqual(respuesta.status_code, 302)
        self.assertTrue(respuesta['Location'].startswith(reverse('cuentas:login')),
                        'Sin sesión válida se exige el inicio de sesión estándar.')

    def test_periodo_invalido_o_desconocido_sigue_rechazandose(self):
        """El parámetro de período mantiene su contrato estándar (400/404)."""
        self.client.force_login(self.delegado)
        ruta = reverse('agenda:funcionario_detalle', args=[self.funcionario.pk])
        self.assertEqual(self.client.get(ruta, {'periodo': 'lateral'}).status_code, 400)
        self.assertEqual(self.client.get(ruta, {'periodo': str(self.periodo.pk + 1000)}
                                        ).status_code, 404)


@override_settings(PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])
class ContextoCompartidoTests(ContextoFicha, FichaResumenBase):
    """S1/S3/S5: la ficha del Delegado publica el mismo contexto compartido que la
    Ficha resumen del Coordinador para la misma persona y período activos, y conserva
    su contexto legado (``filas``, ``total``, ``reconocimiento``, ``conteos``)."""

    def ficha_delegado(self, **parametros):
        self.client.force_login(self.delegado)
        respuesta = self.client.get(reverse('agenda:funcionario_detalle',
                                            args=[self.funcionario.pk]), parametros)
        self.assertEqual(respuesta.status_code, 200)
        return respuesta

    def ficha_coordinador(self):
        self.client.force_login(self.coordinador)
        ruta = RUTA_COORDINADOR.format(delegacion=self.delegacion.pk,
                                       funcionario=self.funcionario.pk)
        respuesta = self.client.get(ruta)
        self.assertEqual(respuesta.status_code, 200)
        return respuesta

    def test_contexto_compartido_igual_al_de_la_ficha_del_coordinador(self):
        del_delegado = self.ficha_delegado()
        for clave in CLAVES_COMPARTIDAS:
            self.exponer(del_delegado, clave,
                          f'La ficha del Delegado debe exponer «{clave}» en su contexto '
                          'compartido (T1).')
        del_coordinador = self.ficha_coordinador()
        for clave in CLAVES_COMPARTIDAS:
            with self.subTest(clave=clave):
                self.assertEqual(del_delegado.context[clave], del_coordinador.context[clave],
                                 f'«{clave}» debe ser idéntico en ambas fichas.')

    def test_filas_meta_con_meta_base_y_ajuste_proporcional(self):
        del_delegado = self.ficha_delegado()
        self.exponer(del_delegado, 'filas_meta',
                      'La ficha del Delegado debe exponer «filas_meta» (T1).')
        filas = del_delegado.context['filas_meta']
        self.assertEqual(len(filas), 1)
        entrada = filas[0]
        self.assertEqual(set(entrada), {'fila', 'meta_base', 'ajustada'},
                         'Cada fila de filas_meta expone fila, meta_base y ajustada.')
        self.assertEqual(entrada['meta_base'], 4)  # asignación personal, no plantilla
        self.assertEqual(entrada['fila'].meta, 3)  # ajustada por 20 días hábiles ausentes
        self.assertEqual(entrada['fila'].avance, 1)
        self.assertEqual(entrada['fila'].falta, 2)
        self.assertEqual(del_delegado.context['conteos'],
                         {'total': 4, 'aprobadas': 1, 'pendientes': 1,
                          'rechazadas': 1, 'sin_evidencia': 1})
        self.assertEqual(del_delegado.context['ausencias_periodo'],
                         [{'tipo': 'licencia_medica', 'inicio': date(2026, 10, 5),
                           'fin': date(2026, 11, 1), 'dias_habiles': 20}])
        self.assertEqual(del_delegado.context['dias_ausencia'], 20)
        self.assertTrue(del_delegado.context['ajuste_metas'])

    def test_registros_de_reconocimiento_del_periodo(self):
        del_delegado = self.ficha_delegado()
        self.exponer(del_delegado, 'registros_reconocimiento',
                      'La ficha del Delegado debe exponer «registros_reconocimiento» (T1).')
        registros = del_delegado.context['registros_reconocimiento']
        self.assertEqual(len(registros), 1)
        registro = registros[0]
        self.assertEqual(registro['fecha'], date(2026, 10, 20))
        self.assertEqual(registro['get_tipo_display'], 'Felicitación')
        self.assertEqual(registro['asunto'], 'Atención ejemplar')
        self.assertEqual(del_delegado.context['reconocimiento']['felicitaciones'], 1)
        self.assertEqual(del_delegado.context['reconocimiento']['delta'], 10)

    def test_banderas_de_visibilidad_verdaderas_con_motivos_disponibles(self):
        """Sin denegación, las banderas comparten visibilidad completa y las etiquetas
        de los motivos están disponibles para la presentación (T2)."""
        del_delegado = self.ficha_delegado()
        self.assertTrue(del_delegado.context['ver_ausencias'])
        self.assertTrue(del_delegado.context['ver_registros'])
        self.assertEqual(del_delegado.context['motivos_ausencia']['licencia_medica'],
                         'Licencia médica')

    def test_contexto_legado_filas_total_reconocimiento_y_conteos_se_conserva(self):
        """El contexto público original (``perfil``) sigue intacto para el Delegado."""
        del_delegado = self.ficha_delegado()
        esperado = selectores.perfil(self.funcionario, self.periodo)
        for clave in CLAVES_LEGADO:
            self.exponer(del_delegado, clave,
                          f'El contexto legado «{clave}» se conserva.')
            with self.subTest(clave=clave):
                self.assertEqual(del_delegado.context[clave], esperado[clave])


@override_settings(PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])
class DelegacionInactivaTests(ContextoFicha, FichaResumenBase):
    """Delegación desactivada: el perfil legado del Delegado sigue abriendo (guardia sin
    cambios), pero sin registros detallados; el Coordinador conserva su alcance."""

    def desactivar(self):
        Delegacion.objects.filter(pk=self.delegacion.pk).update(activa=False)

    def test_perfil_legado_permite_pero_sin_registros_detallados(self):
        self.desactivar()
        self.client.force_login(self.delegado)
        respuesta = self.client.get(reverse('agenda:funcionario_detalle',
                                            args=[self.funcionario.pk]))
        # La guardia legada no comprueba la activación: el estado anterior se conserva.
        self.assertEqual(respuesta.status_code, 200)
        self.exponer(respuesta, 'registros_reconocimiento',
                      'La ficha compartida debe exponer «registros_reconocimiento» (T1), '
                      'aunque la delegación esté inactiva.')
        self.assertEqual(respuesta.context['registros_reconocimiento'], [],
                         'Con la delegación inactiva la ficha del Delegado no expone '
                         'registros detallados de reconocimiento.')
        contenido = respuesta.content.decode()
        self.assertNotIn('Atención ejemplar', contenido,
                         'El detalle del registro no se filtra en la ficha inactiva.')

    def test_banderas_falsas_y_sin_detalle_de_ausencias_ni_registros(self):
        """Con la delegación inactiva las banderas de detalle quedan en False y la
        ficha no expone ausencias, su total ni registros de reconocimiento."""
        self.desactivar()
        self.client.force_login(self.delegado)
        respuesta = self.client.get(reverse('agenda:funcionario_detalle',
                                            args=[self.funcionario.pk]))
        self.assertEqual(respuesta.status_code, 200)
        self.assertFalse(respuesta.context['ver_ausencias'],
                         'Con el permiso denegado no se expone el detalle de ausencias.')
        self.assertFalse(respuesta.context['ver_registros'],
                         'Con el permiso denegado no se exponen registros de reconocimiento.')
        self.assertEqual(respuesta.context['ausencias_periodo'], [])
        self.assertEqual(respuesta.context['dias_ausencia'], 0)
        self.assertFalse(respuesta.context['ajuste_metas'])
        contenido = respuesta.content.decode()
        self.assertNotIn('Licencia médica', contenido,
                         'El motivo detallado de la ausencia no se filtra.')
        self.assertNotIn('Atención ejemplar', contenido,
                         'El asunto del registro no se filtra en la ficha inactiva.')

    def test_ruta_dedicada_de_reconocimiento_deniega_el_detalle(self):
        self.desactivar()
        self.client.force_login(self.delegado)
        respuesta = self.client.get(reverse('organizacion:felicitacion_reclamo_list'))
        self.assertEqual(respuesta.status_code, 403,
                         'La ruta dedicada de reconocimiento niega el detalle a un '
                         'Delegado con delegación inactiva.')

    def test_el_coordinador_conserva_su_alcance_compartido_aun_inactiva(self):
        self.desactivar()
        self.client.force_login(self.coordinador)
        ruta = RUTA_COORDINADOR.format(delegacion=self.delegacion.pk,
                                       funcionario=self.funcionario.pk)
        respuesta = self.client.get(ruta)
        self.assertEqual(respuesta.status_code, 200)
        registros = respuesta.context['registros_reconocimiento']
        self.assertEqual([r['asunto'] for r in registros], ['Atención ejemplar'],
                         'El alcance compartido legítimo del Coordinador se conserva '
                         'aunque la delegación esté inactiva.')
        self.assertEqual(respuesta.context['conteos']['total'], 4)
