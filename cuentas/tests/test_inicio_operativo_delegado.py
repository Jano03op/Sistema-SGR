"""Datos de lectura del inicio operativo compacto del Delegado (T1, S1–S3).

Las pruebas pasan por las páginas públicas de los dos alias del inicio del
Delegado: la misma cola canónica, los compromisos urgentes del Tubo y el
resumen del equipo. Ningún GET escribe registros y ningún filtro ajeno
amplía el alcance; el contexto legado (`mesa`, `mesa_operativa`) se sigue
componiendo hasta que T2 retire la presentación antigua.
"""
from datetime import date, datetime, timedelta
from unittest.mock import patch

from django.test import override_settings
from django.urls import reverse
from django.utils import timezone

from actividades.models import Actividad, CambioActividad, CorreccionActividad, Evidencia, Solicitud
from actividades.servicios import solicitar_correccion
from actividades.tests.base import HOY, BaseActividades, crear_asignacion, crear_usuario
from agenda.cumplimiento import redondear
from agenda.dashboard_delegado_metas import contexto_metas
from agenda.dashboard_delegado_metas_datos import calendario
from agenda.selectores import personal_activo
from cuentas.validadores import Rol
from indicadores.models import Periodo


def crear_solicitud(funcionario, item, dias, **cambios):
    datos = dict(funcionario=funcionario, creador=funcionario, item=item,
                 descripcion='Compromiso (dato ficticio)', contacto='Vecino Demo',
                 telefono='+56912345678', fecha_limite=HOY + timedelta(days=dias))
    datos.update(cambios)
    return Solicitud.objects.create(**datos)


def instante(horas):
    """Un instante conocido del día de prueba (HOY), con zona horaria."""
    base = datetime.combine(HOY, datetime.min.time())
    return timezone.make_aware(base + timedelta(hours=horas))


@override_settings(PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])
class InicioOperativoDelegadoTests(BaseActividades):
    """Escenario base: delegación A con delegado, funcionarios y período abierto."""

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.funcionario2 = crear_usuario(
            'func2.iop@example.com', Rol.FUNCIONARIO, cls.delegacion, cls.otro_cargo)
        cls.funcionario2.first_name = 'Segundo'
        cls.funcionario2.save(update_fields=['first_name'])
        cls.funcionario3 = crear_usuario(
            'func3.iop@example.com', Rol.FUNCIONARIO, cls.delegacion, cls.otro_cargo)
        cls.funcionario3.first_name = 'Tercero'
        cls.funcionario3.save(update_fields=['first_name'])
        cls.funcionario_ajeno = crear_usuario(
            'ajeno.iop@example.com', Rol.FUNCIONARIO, cls.otra_delegacion, cls.cargo)

    def setUp(self):
        super().setUp()
        self.enterContext(patch('django.utils.timezone.localdate', return_value=HOY))

    def inicio(self, usuario=None, parametros=None, ruta='cuentas:inicio'):
        self.client.force_login(usuario or self.delegado)
        return self.client.get(reverse(ruta), parametros or {})

    def datos(self, respuesta):
        return respuesta.context['inicio_operativo']

    def cola(self, respuesta, clave):
        return next(c for c in self.datos(respuesta)['colas'] if c['clave'] == clave)

    def crear_pendiente(self, **cambios):
        return self.crear_evidencia(self.crear_actividad(**cambios))

    def crear_puntaje(self, **cambios):
        evidencia = self.crear_pendiente(**cambios)
        evidencia.aprobar(self.delegado)
        return evidencia

    def crear_correccion(self, **cambios):
        evidencia = self.crear_puntaje(**cambios)
        actividad = evidencia.actividad
        solicitar_correccion(self.delegado, actividad.pk,
                             revision=actividad.revision_puntaje, motivo='Aclarar foto')
        return evidencia

    def crear_credito(self, funcionario, item):
        """Una actividad puntuable aprobada y puntuada: 1 crédito al corte."""
        evidencia = self.crear_pendiente(funcionario=funcionario, item=item)
        evidencia.aprobar(self.delegado)
        evidencia.actividad.revisar_puntaje(
            self.delegado, revision=evidencia.actividad.revision_puntaje,
            tipo='ejecucion', beneficiario='otro', puntuar=True)
        return evidencia

    # --- Alias y roles: los dos alias del inicio reciben los mismos datos ----

    def test_ambos_alias_reciben_el_mismo_inicio_operativo(self):
        self.crear_pendiente()
        self.client.force_login(self.delegado)
        primera = self.client.get(reverse('cuentas:inicio'))
        segunda = self.client.get(reverse('agenda:dashboard'))
        self.assertEqual((primera.status_code, segunda.status_code), (200, 200))
        self.assertTemplateUsed(primera, 'cuentas/home_delegado.html')
        self.assertTemplateUsed(segunda, 'cuentas/home_delegado.html')
        self.assertEqual(self.datos(primera), self.datos(segunda))
        datos = self.datos(primera)
        self.assertEqual(datos['cola'], 'evidencia')
        self.assertEqual(datos['equipo']['url_dashboard'],
                         reverse('agenda:dashboard_analitico')
                         + f'?periodo={self.periodo.pk}')
        self.assertEqual(datos['url_bandeja'], reverse('actividades:cola_validacion'))

    def test_otros_roles_y_anonimo_no_reciben_los_datos_compactos(self):
        for usuario in (self.funcionario, self.coordinador, self.administrador):
            with self.subTest(rol=usuario.rol):
                respuesta = self.inicio(usuario)
                self.assertNotIn('inicio_operativo', respuesta.context)
        self.client.logout()
        for ruta in ('cuentas:inicio', 'agenda:dashboard'):
            with self.subTest(ruta=ruta):
                self.assertEqual(self.client.get(reverse(ruta)).status_code, 302)

    # --- Cola elegida: validación y conteos completos ------------------------

    def test_cola_validada_con_evidencia_por_defecto(self):
        self.crear_pendiente()

        def cola_con(valor):
            respuesta = self.inicio(parametros={'cola': valor})
            self.assertEqual(respuesta.status_code, 200)
            return self.datos(respuesta)['cola']

        self.assertEqual(cola_con(''), 'evidencia')
        for valor, esperado in (('puntaje', 'puntaje'), ('correccion', 'correccion'),
                                ('secreto', 'evidencia')):
            with self.subTest(valor=valor):
                self.assertEqual(cola_con(valor), esperado)

    def test_conteos_completos_y_solo_cinco_filas_de_la_cola_elegida(self):
        for _ in range(7):
            self.crear_pendiente()
        puntaje = self.crear_puntaje()
        self.crear_correccion()
        datos = self.datos(self.inicio())
        self.assertEqual([(c['clave'], c['cantidad']) for c in datos['colas']],
                         [('evidencia', 7), ('puntaje', 1), ('correccion', 1)])
        self.assertEqual(datos['decisiones'], 8)
        self.assertEqual(len(datos['filas']), 5)
        # Solo la cola elegida trae filas; el conteo de las otras queda completo.
        elegida = self.datos(self.inicio(parametros={'cola': 'puntaje'}))
        self.assertEqual(len(elegida['filas']), 1)
        self.assertEqual(elegida['filas'][0]['id'], puntaje.actividad_id)
        self.assertEqual([(c['clave'], c['cantidad']) for c in elegida['colas']],
                         [('evidencia', 7), ('puntaje', 1), ('correccion', 1)])

    # --- Orden canónico: estadio conocido, desconocidos al final, pk de desempate

    def test_orden_del_estadio_conocido_y_desconocidos_al_final(self):
        viejo = self.crear_pendiente()
        medio = self.crear_pendiente()
        oculto = self.crear_pendiente()
        otro = self.crear_pendiente()
        Evidencia.objects.filter(pk=viejo.pk).update(subida_en=instante(1))
        Evidencia.objects.filter(pk=medio.pk).update(subida_en=instante(2))
        # Sin registro de entrega, la fecha del estadio queda desconocida: al
        # final, en orden de pk.
        CambioActividad.objects.filter(
            actividad_id__in=[oculto.actividad_id, otro.actividad_id],
            accion=CambioActividad.Accion.EVIDENCIA_ENTREGADA,
        ).update(accion=CambioActividad.Accion.MODIFICADA)
        filas = self.datos(self.inicio())['filas']
        self.assertEqual([f['id'] for f in filas],
                         [viejo.actividad_id, medio.actividad_id,
                          oculto.actividad_id, otro.actividad_id])
        self.assertEqual(filas[0]['desde'], instante(1))
        self.assertEqual(filas[1]['desde'], instante(2))
        self.assertIsNone(filas[2]['desde'])
        self.assertIsNone(filas[3]['desde'])

    # --- Pantallas reales existentes como destino de cada fila ----------------

    def test_cada_fila_enlaza_su_pantalla_real_autorizada(self):
        pendiente = self.crear_pendiente()
        puntaje = self.crear_puntaje()
        correccion = self.crear_correccion()
        fila = self.datos(self.inicio())['filas'][0]
        self.assertEqual(fila['url'], reverse('actividades:validar', args=[pendiente.pk]))
        self.assertEqual(fila['accion'], 'Revisar evidencia')
        self.assertEqual(self.client.get(fila['url']).status_code, 200)
        fila = self.datos(self.inicio(parametros={'cola': 'puntaje'}))['filas'][0]
        self.assertEqual(fila['url'],
                         reverse('actividades:revisar_puntaje', args=[puntaje.actividad_id]))
        self.assertEqual(fila['accion'], 'Decidir puntaje')
        self.assertEqual(self.client.get(fila['url']).status_code, 200)
        fila = self.datos(self.inicio(parametros={'cola': 'correccion'}))['filas'][0]
        self.assertEqual(fila['url'], reverse('actividades:historial_actividad',
                                              args=[correccion.actividad_id]))
        self.assertEqual(fila['accion'], 'Ver seguimiento')
        self.assertEqual(fila['dueno'], self.funcionario.get_full_name())
        self.assertEqual(self.client.get(fila['url']).status_code, 200)

    # --- Corrección: fecha documentada de SOLICITADA, no la de la evidencia ---

    def test_correccion_orden_y_fecha_usan_la_solicitud_actual(self):
        tardia = self.crear_correccion()      # pk menor, solicitada después
        temprana = self.crear_correccion()    # pk mayor, solicitada antes
        CorreccionActividad.objects.filter(
            actividad=tardia.actividad).update(solicitada_en=instante(11))
        CorreccionActividad.objects.filter(
            actividad=temprana.actividad).update(solicitada_en=instante(10))
        # La evidencia de «tardia» es más antigua: si el orden o la fecha
        # usaran la evidencia, «tardia» saldría primero y con otra fecha.
        Evidencia.objects.filter(pk=tardia.pk).update(subida_en=instante(1))
        Evidencia.objects.filter(pk=temprana.pk).update(subida_en=instante(2))
        filas = self.datos(self.inicio(parametros={'cola': 'correccion'}))['filas']
        self.assertEqual([f['id'] for f in filas],
                         [temprana.actividad_id, tardia.actividad_id])
        self.assertEqual(filas[0]['desde'], instante(10))
        self.assertNotEqual(filas[0]['desde'], instante(2))

    # --- Enlaces de cola: parámetros validados y ancla estable ----------------

    def test_enlaces_de_cola_preservan_periodo_cargo_y_ancla(self):
        self.crear_pendiente()
        filtrada = self.inicio(parametros={'cargo': self.otro_cargo.pk})
        urls = {c['clave']: c['url'] for c in self.datos(filtrada)['colas']}
        esperado = lambda clave: ('?cola=%s&periodo=%d&cargo=%d#mod-resolver-titulo'
                                  % (clave, self.periodo.pk, self.otro_cargo.pk))
        self.assertEqual(urls['evidencia'], esperado('evidencia'))
        self.assertEqual(urls['puntaje'], esperado('puntaje'))
        self.assertEqual(urls['correccion'], esperado('correccion'))
        self.assertTrue(self.cola(filtrada, 'evidencia')['actual'])
        self.assertFalse(self.cola(filtrada, 'puntaje')['actual'])
        # Sin cargo elegido: el período resuelto y el ancla siguen presentes.
        base = {c['clave']: c['url'] for c in self.datos(self.inicio())['colas']}
        self.assertEqual(base['puntaje'],
                         f'?cola=puntaje&periodo={self.periodo.pk}#mod-resolver-titulo')

    # --- Alcance: otra delegación no ve registros ni amplía filtros -----------

    def test_alcance_ajeno_no_ve_registros_ni_amplia_filtros(self):
        propia = self.crear_pendiente()
        ajena = self.crear_pendiente(funcionario=self.funcionario_ajeno,
                                     item=self.item_otra_delegacion)
        # El delegado ajeno solo ve lo de su propia delegación; un cargo
        # elaborado de otra delegación no filtra ni amplía el alcance.
        respuesta = self.inicio(self.delegado_ajeno,
                                parametros={'cargo': self.cargo.pk})
        datos = self.datos(respuesta)
        self.assertEqual(datos['cola'], 'evidencia')
        self.assertEqual([(c['clave'], c['cantidad']) for c in datos['colas']],
                         [('evidencia', 1), ('puntaje', 0), ('correccion', 0)])
        self.assertEqual([f['id'] for f in datos['filas']], [ajena.actividad_id])
        self.assertNotContains(respuesta, propia.actividad.codigo)
        # El delegado propio ve la suya y nada de la otra delegación.
        propios = self.datos(self.inicio())
        self.assertEqual(propios['colas'][0]['cantidad'], 1)
        self.assertEqual([f['id'] for f in propios['filas']], [propia.actividad_id])
        self.assertEqual(self.datos(self.inicio(
            self.delegado_ajeno, {'cargo': self.cargo.pk}))['colas'][0]['cantidad'], 1)

    # --- Período cerrado, futuro o ausente: solo consulta ---------------------

    def test_periodo_cerrado_es_solo_consulta(self):
        self.crear_pendiente()
        self.periodo.abierto = False
        self.periodo.save()
        datos = self.datos(self.inicio(parametros={'periodo': self.periodo.pk}))
        self.assertTrue(datos['cerrado'])
        self.assertFalse(datos['cola_abierta'])
        self.assertEqual(datos['filas'], [])
        self.assertEqual([(c['clave'], c['cantidad']) for c in datos['colas']],
                         [('evidencia', 0), ('puntaje', 0), ('correccion', 0)])
        self.assertEqual(datos['compromisos']['filas'], [])
        self.assertFalse(datos['compromisos']['urgente'])
        self.assertIsNone(datos['compromisos']['vencidos'])
        self.assertIsNone(datos['equipo']['vencidos'])

    def test_periodo_ausente_o_futuro_declara_lo_desconocido(self):
        self.crear_pendiente()
        Periodo.objects.all().delete()
        respuesta = self.inicio()
        datos = self.datos(respuesta)
        self.assertNotContains(respuesta, 'role="meter"')
        self.assertContains(respuesta, 'Avance no disponible sin período')
        self.assertFalse(datos['hay_periodo'])
        self.assertFalse(datos['cola_abierta'])
        self.assertEqual(datos['compromisos']['filas'], [])
        self.assertIsNone(datos['compromisos']['vencidos'])
        self.assertIsNone(datos['equipo']['bajo_ritmo'])
        self.assertIsNone(datos['equipo']['vencidos'])
        # Un período abierto a futuro no es el actual: sin urgencia ni ritmo,
        # y no se confunde con un cero legítimo.
        Periodo.objects.create(nombre='Futuro', fecha_inicio=date(2027, 1, 1),
                               fecha_fin=date(2027, 12, 31), abierto=True)
        respuesta = self.inicio()
        datos = self.datos(respuesta)
        self.assertTrue(datos['hay_periodo'])
        self.assertFalse(datos['cola_abierta'])
        self.assertNotContains(respuesta, 'aria-label="Colas de revisión"')
        self.assertNotContains(respuesta, 'Ver toda la bandeja de revisión →')
        self.assertFalse(datos['compromisos']['urgente'])
        self.assertIsNone(datos['compromisos']['vencidos'])
        self.assertIsNone(datos['equipo']['bajo_ritmo'])

    # --- Compromisos: urgentes del Tubo, tope seis y vencidos del conjunto ----

    def test_compromisos_urgentes_tope_seis_y_vencidos_del_conjunto(self):
        vencidas = [crear_solicitud(self.funcionario, self.item, -dias)
                    for dias in (1, 3, 5, 7, 9, 11, 13)]
        hoy = crear_solicitud(self.funcionario, self.item, 0)
        en_plazo = crear_solicitud(self.funcionario, self.item, 40)
        realizada = crear_solicitud(self.funcionario, self.item, -2, estado='realizado',
                                    actividad=self.crear_actividad())
        retirada = crear_solicitud(self.funcionario, self.item, 2, estado='retirado')
        fuera = crear_solicitud(self.funcionario, self.item, -5,
                                fecha_limite=date(2026, 9, 20))
        ajena = crear_solicitud(self.funcionario_ajeno, self.item_otra_delegacion, -1)
        compromisos = self.datos(self.inicio())['compromisos']
        filas = compromisos['filas']
        ordenadas = sorted(vencidas, key=lambda s: (s.fecha_limite, s.pk))
        por_codigo = {s.codigo: s for s in ordenadas[:6]}
        self.assertTrue(compromisos['urgente'])
        self.assertEqual(len(filas), 6)
        self.assertEqual([f['codigo'] for f in filas],
                         [s.codigo for s in ordenadas[:6]])
        self.assertEqual(compromisos['vencidos'], 7)
        excluidos = [en_plazo, realizada, retirada, fuera, ajena]
        self.assertEqual([f['codigo'] for f in filas
                          if f['codigo'] in {s.codigo for s in excluidos}], [])
        for fila in filas:
            solicitud = por_codigo[fila['codigo']]
            self.assertEqual(fila['url'],
                             reverse('actividades:solicitud_detalle', args=[solicitud.pk]))
            self.assertEqual(fila['texto_plazo'], 'Vencida')
            dias = HOY - solicitud.fecha_limite
            self.assertEqual(fila['texto'], 'Está vencida hace %d día%s'
                             % (dias.days, '' if dias.days == 1 else 's'))
        # El conteo usa el mismo conjunto que el listado: el delegado ajeno
        # ve solo el compromiso de su propia delegación (cero no es vacío).
        propios = self.datos(self.inicio(self.delegado_ajeno))
        self.assertTrue(propios['compromisos']['urgente'])
        self.assertEqual([f['codigo'] for f in propios['compromisos']['filas']],
                         [ajena.codigo])
        self.assertEqual(propios['compromisos']['vencidos'], 1)
        self.assertEqual(propios['equipo']['vencidos'], 1)

    # --- Resumen del equipo: fórmula canónica y ritmo de Metas ----------------

    def test_resumen_equipo_reutiliza_total_y_sigue_el_ritmo_de_metas(self):
        crear_asignacion(self.funcionario, self.item, objetivo=60)
        crear_asignacion(self.funcionario2, self.item_otro_cargo, objetivo=60)
        crear_asignacion(self.funcionario3, self.item_otro_cargo, objetivo=60)
        for _ in range(2):                    # f1: 2 de ~10 → bajo el ritmo
            self.crear_credito(self.funcionario, self.item)
        for _ in range(11):                   # f3: 11 ≥ referencia → al ritmo
            self.crear_credito(self.funcionario3, self.item_otro_cargo)
        respuesta = self.inicio()
        datos = self.datos(respuesta)['equipo']
        self.assertEqual(datos['activos'], 3)
        self.assertEqual(datos['total'], redondear(respuesta.context['total']))
        corte, estado, habiles, transcurridos, _ = calendario(self.periodo)
        self.assertEqual(estado, 'en_curso')
        referencia = 60 * transcurridos // habiles
        self.assertEqual(datos['bajo_ritmo'],
                         sum(1 for avance in (2, 0, 11) if referencia > avance))
        self.assertEqual(datos['asignaciones'], 3)
        # Misma aritmética que el panel de Metas (referencia y créditos al corte).
        personas = list(personal_activo(self.delegacion.pk).select_related('cargo'))
        metas = contexto_metas(self.delegado, personas, self.periodo, {},
                               {'cargo': None, 'filtros_descartados': False})['metas']
        self.assertEqual(datos['bajo_ritmo'], metas['total']['bajo_ritmo'])
        self.assertEqual(datos['asignaciones'], metas['total']['asignaciones'])
        # Otro delegado con dotación sin metas: cero legítimo, no desconocido.
        propios = self.datos(self.inicio(self.delegado_ajeno))['equipo']
        self.assertEqual(propios['activos'], 1)
        self.assertEqual(propios['bajo_ritmo'], 0)
        self.assertEqual(propios['asignaciones'], 0)
        self.assertEqual(propios['total'], 0)

    # --- El contexto legado sigue compuesto hasta T2 --------------------------

    def test_los_contextos_legados_siguen_compuestos(self):
        self.crear_pendiente()
        self.crear_puntaje()
        crear_solicitud(self.funcionario, self.item, 2)
        respuesta = self.inicio()
        self.assertIn('mesa', respuesta.context)
        self.assertIn('revisiones', respuesta.context['mesa'])
        self.assertIn('alertas', respuesta.context['mesa'])
        self.assertIn('mesa_operativa', respuesta.context)
        self.assertTrue(respuesta.context['mesa_operativa']['revision']['abierta'])
        self.assertEqual(self.datos(respuesta)['cola'], 'evidencia')

    # --- Ningún GET escribe registros -----------------------------------------

    def test_el_get_compacto_no_escribe_registros(self):
        self.crear_pendiente()
        self.crear_puntaje()
        self.crear_correccion()
        crear_solicitud(self.funcionario, self.item, 2)
        modelos = (Actividad, Evidencia, Solicitud, CorreccionActividad)
        antes = [list(modelo.objects.order_by('pk').values()) for modelo in modelos]
        self.inicio()
        self.inicio(parametros={'cola': 'correccion'})
        self.inicio(ruta='agenda:dashboard')
        self.assertEqual(antes, [list(modelo.objects.order_by('pk').values())
                                 for modelo in modelos])
