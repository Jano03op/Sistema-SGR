"""Mesa operativa del inicio del Delegado (T1) y su bandeja compacta (T2).

Las pruebas pasan por las páginas públicas de los dos alias del inicio del
Delegado: el contexto legado de la mesa (colas de revisión separadas, equipo
con «Sin meta» distinto de 0 %, compromisos con sus reglas de plazo vigentes
y organizaciones de la propia delegación) sigue compuesto como contrato
independiente, y la presentación compacta de T2 usa ``inicio_operativo``.
Ningún GET escribe registros y ningún filtro ajeno amplía alcance.
"""
from datetime import date, timedelta
from unittest.mock import patch

from django.test import override_settings
from django.urls import reverse

from actividades.models import Solicitud
from actividades.tests.base import HOY, BaseActividades, crear_asignacion, crear_usuario
from cuentas.validadores import Rol
from indicadores.models import Periodo
from organizacion.models import OrganizacionComunitaria


def crear_solicitud(funcionario, item, dias, **cambios):
    datos = dict(funcionario=funcionario, creador=funcionario, item=item,
                 descripcion='Compromiso (dato ficticio)', contacto='Vecino Demo',
                 telefono='+56912345678', fecha_limite=HOY + timedelta(days=dias))
    datos.update(cambios)
    return Solicitud.objects.create(**datos)


@override_settings(PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])
class MesaOperativaTests(BaseActividades):
    """Escenario base: delegación A con funcionarios, actividad y catálogo."""

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.funcionario2 = crear_usuario(
            'func2@example.com', Rol.FUNCIONARIO, cls.delegacion, cls.otro_cargo)
        cls.funcionario2.first_name = 'Segundo'
        cls.funcionario2.save(update_fields=['first_name'])
        cls.organizacion = OrganizacionComunitaria.objects.create(
            nombre='Junta Demo', delegacion=cls.delegacion)
        cls.organizacion_otra = OrganizacionComunitaria.objects.create(
            nombre='Club Demo B', delegacion=cls.otra_delegacion)
        cls.periodo_previo = Periodo.objects.create(
            nombre='Trimestre previo', fecha_inicio=date(2026, 7, 1),
            fecha_fin=date(2026, 9, 30), abierto=True)

    def setUp(self):
        super().setUp()
        self.enterContext(patch('django.utils.timezone.localdate', return_value=HOY))
        # El período previo queda cerrado, como en la operación real.
        self.periodo_previo.abierto = False
        self.periodo_previo.save()

    def inicio(self, usuario=None, parametros=None, ruta='cuentas:inicio'):
        self.client.force_login(usuario or self.delegado)
        return self.client.get(reverse(ruta), parametros or {})

    def mesa(self, respuesta):
        return respuesta.context['mesa_operativa']

    def cola(self, respuesta, clave):
        return next(c for c in self.mesa(respuesta)['revision']['colas']
                    if c['clave'] == clave)

    def crear_pendiente(self, **cambios):
        return self.crear_evidencia(self.crear_actividad(**cambios))

    def registrar_en_previo(self, creador):
        """Crea un registro fechado en el período previo y lo vuelve a cerrar."""
        self.periodo_previo.abierto = True
        self.periodo_previo.save()
        try:
            return creador()
        finally:
            self.periodo_previo.abierto = False
            self.periodo_previo.save()

    def crear_puntaje(self, **cambios):
        evidencia = self.crear_pendiente(**cambios)
        evidencia.aprobar(self.delegado)
        return evidencia

    def crear_correccion(self, **cambios):
        from actividades.servicios import solicitar_correccion

        evidencia = self.crear_puntaje(**cambios)
        actividad = evidencia.actividad
        solicitar_correccion(self.delegado, actividad.pk,
                             revision=actividad.revision_puntaje, motivo='Aclarar foto')
        return evidencia

    # --- Alias del inicio y roles (S3): la mesa solo vive en el inicio del Delegado ---

    def test_ambos_alias_muestran_la_mesa(self):
        for ruta in ('cuentas:inicio', 'agenda:dashboard'):
            with self.subTest(ruta=ruta):
                respuesta = self.inicio(ruta=ruta)
                self.assertEqual(respuesta.status_code, 200)
                self.assertTemplateUsed(respuesta, 'cuentas/home_delegado.html')
                self.assertIn('mesa_operativa', respuesta.context)
                for texto in ('Por resolver', 'Resumen rápido del equipo',
                              'Próximos compromisos', 'Ver listado completo en El Tubo'):
                    self.assertContains(respuesta, texto)

    def test_otros_roles_mantienen_su_inicio_sin_mesa(self):
        for usuario in (self.funcionario, self.coordinador, self.administrador):
            with self.subTest(rol=usuario.rol):
                respuesta = self.inicio(usuario)
                self.assertNotIn('mesa_operativa', respuesta.context)
                self.assertNotContains(respuesta, 'Por resolver')
                self.assertNotContains(respuesta, 'Seguimiento del equipo')

    # --- Colas de revisión separadas (S1): decisión propia vs. corrección ajena ---

    def test_colas_separadas_con_enlaces_propios(self):
        pendiente = self.crear_pendiente()
        puntaje = self.crear_puntaje()
        correccion = self.crear_correccion()
        respuesta = self.inicio()
        mesa = self.mesa(respuesta)
        self.assertTrue(mesa['revision']['abierta'])
        self.assertEqual(mesa['revision']['total'], 2)
        evidencia = self.cola(respuesta, 'evidencia')
        self.assertEqual(evidencia['cantidad'], 1)
        self.assertEqual(evidencia['filas'][0]['url'],
                         reverse('actividades:validar', args=[pendiente.pk]))
        self.assertContains(respuesta, 'Revisar evidencia')
        # La pestaña elegida lista sus casos; las otras solo cuentan.
        puntajes = self.cola(respuesta, 'puntaje')
        self.assertEqual(puntajes['cantidad'], 1)
        self.assertEqual(puntajes['filas'][0]['url'],
                         reverse('actividades:revisar_puntaje', args=[puntaje.actividad_id]))
        de_puntaje = self.inicio(parametros={'cola': 'puntaje'})
        self.assertContains(de_puntaje, 'Decidir puntaje')
        self.assertNotContains(de_puntaje, 'Revisar evidencia')
        espera = self.cola(respuesta, 'correccion')
        self.assertEqual(espera['cantidad'], 1)
        self.assertEqual(espera['filas'][0]['url'],
                         reverse('actividades:historial_actividad',
                                 args=[correccion.actividad_id]))
        de_correccion = self.inicio(parametros={'cola': 'correccion'})
        self.assertContains(de_correccion, 'Ver seguimiento')
        self.assertContains(de_correccion, 'En corrección')
        # La corrección esperando al funcionario no cuenta como decisión propia.
        self.assertEqual(mesa['revision']['total'],
                         sum(c['cantidad'] for c in mesa['revision']['colas']
                             if c['clave'] != 'correccion'))

    def test_las_colas_estan_acotadas_a_unas_cuantas_filas(self):
        for _ in range(7):
            self.crear_pendiente()
        respuesta = self.inicio()
        evidencia = self.cola(respuesta, 'evidencia')
        self.assertEqual(evidencia['cantidad'], 7)
        self.assertEqual(len(evidencia['filas']), 5)

    def test_conteo_acotado_al_periodo_elegido(self):
        self.crear_pendiente()
        previa = self.registrar_en_previo(
            lambda: self.crear_pendiente(fecha=date(2026, 8, 10)))
        respuesta = self.inicio()
        self.assertEqual(self.cola(respuesta, 'evidencia')['cantidad'], 1)
        self.assertNotContains(respuesta, previa.actividad.codigo)
        # El período cerrado es retrospectivo: sin colas accionables.
        retro = self.inicio(parametros={'periodo': self.periodo_previo.pk})
        self.assertFalse(self.mesa(retro)['revision']['abierta'])
        self.assertContains(retro, 'Período cerrado · Solo consulta')
        self.assertNotContains(retro, 'Revisar evidencia')
        self.assertNotContains(retro, 'Decidir puntaje')

    def test_conteo_acotado_al_cargo_elegido_y_enlaces_estables(self):
        self.crear_pendiente()
        otra = self.crear_pendiente(funcionario=self.funcionario2,
                                    item=self.item_otro_cargo)
        filtrada = self.inicio(parametros={'cargo': self.otro_cargo.pk})
        mesa = self.mesa(filtrada)
        self.assertEqual(mesa['cargo_actual'], str(self.otro_cargo.pk))
        self.assertEqual(self.cola(filtrada, 'evidencia')['cantidad'], 1)
        self.assertContains(filtrada, otra.actividad.codigo)
        self.assertNotContains(filtrada, reverse('agenda:funcionario_detalle',
                                                 args=[self.funcionario.pk]))
        # El enlace de cola conserva el período elegido y el cargo (ancla estable).
        url_cola = (f"?cola=evidencia&amp;periodo={self.periodo.pk}"
                    f"&amp;cargo={self.otro_cargo.pk}#mod-resolver-titulo")
        self.assertContains(filtrada, url_cola)
        # Los chips «Todos los cargos» ya no existen en el inicio compacto.
        self.assertNotContains(filtrada, 'Todos los cargos')

    def test_cargo_ajeno_o_invalido_se_ignora_sin_ampliar_alcance(self):
        self.crear_pendiente()
        # Un valor no numérico o inexistente vuelve a «Todos los cargos».
        for valor in ('x', '99999', self.cargo.pk):
            with self.subTest(valor=valor):
                respuesta = self.inicio(self.delegado_ajeno,
                                        parametros={'cargo': valor})
                mesa = self.mesa(respuesta)
                self.assertEqual(mesa['cargo_actual'], '')
                self.assertNotContains(respuesta, 'ACT-2026')

    def test_delegacion_ajena_no_ve_registros_de_otra(self):
        ajena = self.crear_pendiente()
        ajena_puntaje = self.crear_puntaje()
        respuesta = self.inicio(self.delegado_ajeno)
        self.assertEqual(self.mesa(respuesta)['revision']['total'], 0)
        self.assertNotContains(respuesta, ajena.actividad.codigo)
        self.assertNotContains(respuesta, ajena_puntaje.actividad.codigo)
        # Un cargo elaborado de otra delegación no expone registros ni filtra.
        respuesta = self.inicio(self.delegado_ajeno,
                                parametros={'cargo': self.cargo.pk})
        self.assertEqual(self.mesa(respuesta)['cargo_actual'], '')
        self.assertNotContains(respuesta, ajena.actividad.codigo)

    # --- Equipo: «Sin meta» no es 0 % (S2) ---

    def test_sin_meta_se_distingue_del_cero(self):
        crear_asignacion(self.funcionario, self.item, objetivo=4)
        respuesta = self.inicio()
        personas = self.mesa(respuesta)['equipo']['personas']
        por_nombre = {p['nombre']: p for p in personas}
        con_meta = por_nombre[self.funcionario.get_full_name()]
        sin_meta = por_nombre[self.funcionario2.get_full_name()]
        self.assertTrue(con_meta['con_meta'])
        self.assertEqual(con_meta['total'], 0)
        self.assertFalse(sin_meta['con_meta'])
        self.assertIsNone(sin_meta['total'])
        # La barra del cargo sin metas muestra «Sin meta», no 0 %: en el inicio
        # compacto la distinción vive en el contexto, no en tarjetas de cargo.
        filas = {f['nombre']: f for f in self.mesa(respuesta)['equipo']['filas']}
        self.assertEqual(filas[self.cargo.nombre]['texto'], '0 %')
        self.assertEqual(filas[self.otro_cargo.nombre]['texto'], 'Sin meta')

    def test_grafico_de_cargo_promedia_solo_quienes_tienen_meta(self):
        crear_asignacion(self.funcionario, self.item, objetivo=4)
        puntaje = self.crear_puntaje()
        puntaje.actividad.revisar_puntaje(
            self.delegado, revision=puntaje.actividad.revision_puntaje,
            tipo='ejecucion', beneficiario='otro', puntuar=True)  # 1 de 4 = 25 %
        respuesta = self.inicio(parametros={'cargo': self.cargo.pk})
        filas = self.mesa(respuesta)['equipo']['filas']
        # Las barras siempre listan todos los cargos del equipo; el elegido
        # queda marcado y el promedio solo suma a quienes tienen meta.
        self.assertEqual([f['nombre'] for f in filas],
                         [self.cargo.nombre, self.otro_cargo.nombre])
        fila = next(f for f in filas if f['nombre'] == self.cargo.nombre)
        self.assertTrue(fila['elegido'])
        self.assertEqual(fila['texto'], '25 %')
        self.assertEqual(fila['con_meta'], 1)
        self.assertEqual(fila['sin_meta'], 0)

    # --- Logro por persona: etiqueta correcta y estados en lote (A) ---

    def test_avance_intermedio_y_conteos_por_persona_en_lote(self):
        crear_asignacion(self.funcionario, self.item, objetivo=4)
        for _ in range(3):                           # 3 de 4 = 75 % · ámbar
            puntaje = self.crear_puntaje()
            puntaje.actividad.revisar_puntaje(
                self.delegado, revision=puntaje.actividad.revision_puntaje,
                tipo='ejecucion', beneficiario='otro', puntuar=True)
        self.crear_pendiente()                       # f1: 1 pendiente de revisión
        self.crear_actividad(funcionario=self.funcionario2,
                             item=self.item_otro_cargo)   # f2: sin evidencia
        respuesta = self.inicio()
        personas = {p['nombre']: p
                    for p in self.mesa(respuesta)['equipo']['personas']}
        primero = personas[self.funcionario.get_full_name()]
        segundo = personas[self.funcionario2.get_full_name()]
        self.assertTrue(primero['con_meta'])
        self.assertEqual(primero['total'], 75)
        # El texto de logro es un dato del contexto, no una tarjeta en pantalla.
        self.assertEqual(primero['texto_seguimiento'], 'Avance intermedio')
        self.assertEqual(primero['pendientes'], 1)
        self.assertEqual(primero['sin_evidencia'], 0)
        self.assertFalse(segundo['con_meta'])
        self.assertEqual(segundo['pendientes'], 0)
        self.assertEqual(segundo['sin_evidencia'], 1)

    def test_el_medidor_del_equipo_declara_su_poblacion(self):
        crear_asignacion(self.funcionario, self.item, objetivo=2)
        puntaje = self.crear_puntaje()
        puntaje.actividad.revisar_puntaje(
            self.delegado, revision=puntaje.actividad.revision_puntaje,
            tipo='ejecucion', beneficiario='otro', puntuar=True)  # 50 %
        respuesta = self.inicio()
        # El medidor lineal del inicio compacto usa a todos los activos
        # (50 % y sin meta → 25 %) y declara su población.
        self.assertContains(respuesta, 'incluye a todos los funcionarios activos')
        self.assertContains(respuesta, '<b>25%</b>')
        self.assertEqual(respuesta.context['inicio_operativo']['equipo']['total'], 25)

    def test_el_medidor_escala_la_pista_al_tope_de_120(self):
        """La pista mide contra el tope 0–120: 60 % es la mitad, no el 60 %."""
        from agenda import selectores

        def con_total(total):
            original = selectores.equipo_delegacion

            def ajustado(delegacion_id, periodo):
                datos = original(delegacion_id, periodo)
                datos['total'] = total
                return datos

            return ajustado

        with patch('agenda.selectores.equipo_delegacion', con_total(60)):
            respuesta = self.inicio()
        # ARIA declara el valor real sobre la escala 0–120.
        self.assertContains(respuesta, 'aria-valuenow="60"')
        # Y la pista es proporcional: 60 de 120 es la mitad de la barra.
        self.assertContains(respuesta, '<b style="width: 50%"></b>')
        # La cifra visible sigue siendo el promedio real del equipo.
        self.assertContains(respuesta, '<b>60%</b>')
        # Un cero legítimo se queda en cero: pista vacía, no dato faltante.
        with patch('agenda.selectores.equipo_delegacion', con_total(0)):
            respuesta = self.inicio()
        self.assertContains(respuesta, 'aria-valuenow="0"')
        self.assertContains(respuesta, '<b style="width: 0%"></b>')

    def test_el_resumen_del_equipo_declara_poblacion_y_etiquetas(self):
        self.crear_pendiente(funcionario=self.funcionario2, item=self.item_otro_cargo)
        crear_solicitud(self.funcionario, self.item, 2)
        respuesta = self.inicio()
        # El medidor lineal declara su valor y el botón de detalle lleva
        # etiqueta accesible con el título del compromiso.
        self.assertContains(respuesta, 'role="meter"')
        self.assertContains(respuesta, 'aria-valuenow')
        self.assertContains(respuesta, 'aria-label="Ver detalle: ')

    # --- Compromisos: orden, estados y exclusiones vigentes (S4) ---

    def test_proximos_compromisos_orden_y_estados(self):
        vencida = crear_solicitud(self.funcionario, self.item, -3)
        por_vencer = crear_solicitud(self.funcionario, self.item, 2)
        en_plazo = crear_solicitud(self.funcionario, self.item, 40)
        realizada = crear_solicitud(self.funcionario, self.item, -1, estado='realizado',
                                    actividad=self.crear_actividad())
        retirada = crear_solicitud(self.funcionario, self.item, 1, estado='retirado')
        respuesta = self.inicio()
        mesa = self.mesa(respuesta)
        codigos = [f['codigo'] for f in mesa['compromisos']['filas']]
        self.assertEqual(codigos,
                         [vencida.codigo, por_vencer.codigo, en_plazo.codigo])
        # Realizada y retirada quedan fuera del listado de próximos.
        self.assertNotIn(realizada.codigo, codigos)
        self.assertNotIn(retirada.codigo, codigos)
        self.assertContains(respuesta, 'Vencida')
        self.assertContains(respuesta, 'Por vencer')
        # Solo urgentes: «En plazo» queda fuera del listado compacto.
        self.assertNotContains(respuesta, 'En plazo')
        self.assertContains(respuesta, 'Ver listado completo en El Tubo')

    def test_los_compromisos_se_limitan_a_unas_cuantas_filas(self):
        for _ in range(7):
            crear_solicitud(self.funcionario, self.item, 30)
        respuesta = self.inicio()
        self.assertEqual(len(self.mesa(respuesta)['compromisos']['filas']), 6)

    def test_compromisos_del_periodo_cerrado_son_consulta(self):
        cierre = self.periodo_previo.fecha_inicio + timedelta(days=5)
        self.registrar_en_previo(
            lambda: self.crear_pendiente(fecha=cierre))
        antiguo = crear_solicitud(self.funcionario, self.item,
                                  -3, fecha_limite=cierre, estado='pendiente')
        respuesta = self.inicio(parametros={'periodo': self.periodo_previo.pk})
        filas = self.mesa(respuesta)['compromisos']['filas']
        self.assertEqual([f['codigo'] for f in filas], [antiguo.codigo])
        # Sin urgencia en un período cerrado: ni chips de plazo ni listado.
        self.assertNotContains(respuesta, 'Vencida')

    # --- Organizaciones: catálogo propio con la FK del registro (S4) ---

    def test_organizaciones_de_la_propia_delegacion_cuentan_por_fk(self):
        self.crear_pendiente(organizacion=self.organizacion)
        self.crear_pendiente(organizacion=self.organizacion)
        # Vínculo con una organización de otra delegación: no entra en mi catálogo.
        self.crear_pendiente(organizacion=self.organizacion_otra)
        respuesta = self.inicio()
        mesa = self.mesa(respuesta)['organizaciones']
        # Solo el catálogo de la propia delegación; el vínculo de otra
        # delegación no entra aunque la actividad sea de mi equipo.
        self.assertEqual([f['nombre'] for f in mesa['filas']], ['Junta Demo'])
        self.assertEqual(mesa['filas'][0]['vinculadas'], 2)
        self.assertFalse(mesa['filas'][0]['sin_vinculo'])

    # --- Cobertura (C): el vínculo exige la delegación del funcionario ---

    def test_el_vinculo_exige_la_delegacion_del_funcionario(self):
        self.crear_pendiente(organizacion=self.organizacion)
        # Actividad de un funcionario trasladado a otra delegación, vinculada
        # por error a una organización de mi catálogo: no entra en mi conteo.
        self.crear_pendiente(funcionario=crear_usuario(
                                 'trasladado@example.com', Rol.FUNCIONARIO,
                                 self.otra_delegacion, self.cargo),
                             item=self.item_otra_delegacion,
                             organizacion=self.organizacion)
        respuesta = self.inicio()
        fila = self.mesa(respuesta)['organizaciones']['filas'][0]
        self.assertEqual(fila['nombre'], 'Junta Demo')
        self.assertEqual(fila['vinculadas'], 1)

    def test_organizacion_inactiva_no_denomina_en_periodo_abierto(self):
        inactiva = OrganizacionComunitaria.objects.create(
            nombre='Sede Inactiva', delegacion=self.delegacion, activa=False)
        self.crear_pendiente(organizacion=self.organizacion)
        respuesta = self.inicio()
        nombres = [f['nombre'] for f in self.mesa(respuesta)['organizaciones']['filas']]
        self.assertNotIn('Sede Inactiva', nombres)
        self.assertIn('Junta Demo', nombres)

    # --- Período cerrado: sin acciones, historia fiel (B) ---

    def test_periodo_cerrado_retira_las_acciones_de_revision(self):
        self.registrar_en_previo(
            lambda: self.crear_pendiente(fecha=date(2026, 8, 10),
                                         organizacion=self.organizacion))
        respuesta = self.inicio(parametros={'periodo': self.periodo_previo.pk})
        # Sin accesos de cola actual junto a la copia histórica (los textos
        # del menú lateral no cuentan: se usa el marcado propio del inicio).
        self.assertNotContains(
            respuesta, '<a class="btn primary" href="%s">Asignar actividad</a>'
            % reverse('actividades:asignar'))
        self.assertNotContains(respuesta, 'Ver toda la bandeja de revisión')
        # La navegación del menú lateral se conserva.
        self.assertContains(respuesta, reverse('actividades:cambios'))

    def test_periodo_cerrado_muestra_realizados_con_estado_y_sin_accion(self):
        actividad = self.registrar_en_previo(
            lambda: self.crear_actividad(fecha=self.periodo_previo.fecha_inicio
                                         + timedelta(days=5)))
        realizada = crear_solicitud(
            self.funcionario, self.item, -3,
            fecha_limite=self.periodo_previo.fecha_inicio + timedelta(days=10),
            estado='realizado', actividad=actividad)
        respuesta = self.inicio(parametros={'periodo': self.periodo_previo.pk})
        fila = self.mesa(respuesta)['compromisos']['filas'][0]
        self.assertEqual(fila['estado'], 'Realizado')
        # El detalle existente permite cambiar el estado: no se ofrece aquí.
        self.assertNotContains(
            respuesta, reverse('actividades:solicitud_detalle', args=[realizada.pk]))

    def test_periodo_cerrado_lista_solo_organizaciones_con_vinculo(self):
        self.registrar_en_previo(
            lambda: self.crear_pendiente(fecha=date(2026, 8, 10),
                                         organizacion=self.organizacion))
        respuesta = self.inicio(parametros={'periodo': self.periodo_previo.pk})
        mesa = self.mesa(respuesta)['organizaciones']
        self.assertTrue(mesa['cerrado'])
        self.assertEqual([f['nombre'] for f in mesa['filas']], ['Junta Demo'])

    # --- Período ausente (S3): inicio estable, sin colas ni datos inventados ---

    def test_sin_periodo_abierto_el_inicio_responde_y_no_ofrece_colas(self):
        self.crear_pendiente()
        self.periodo.abierto = False
        self.periodo.save()
        respuesta = self.inicio()
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, 'No hay un período abierto.')
        self.assertFalse(self.mesa(respuesta)['revision']['abierta'])
        self.assertNotContains(respuesta, 'Revisar evidencia')
        self.assertNotContains(respuesta, 'Período cerrado · Solo consulta')

    def test_sin_ningun_periodo_registrado_el_inicio_responde(self):
        Periodo.objects.all().delete()
        respuesta = self.inicio()
        self.assertEqual(respuesta.status_code, 200)
        self.assertFalse(self.mesa(respuesta)['revision']['abierta'])

    # --- La mesa no escribe registros (S1): lectura pura ---

    def test_el_get_de_la_mesa_no_modifica_registros(self):
        self.crear_pendiente()
        self.crear_puntaje()
        self.crear_correccion()
        crear_solicitud(self.funcionario, self.item, 2)
        from actividades.models import Actividad, Evidencia
        modelos = (Actividad, Evidencia, Solicitud)
        antes = [list(modelo.objects.order_by('pk').values()) for modelo in modelos]
        self.inicio()
        self.inicio(ruta='agenda:dashboard')
        self.assertEqual(antes, [list(modelo.objects.order_by('pk').values())
                                 for modelo in modelos])
