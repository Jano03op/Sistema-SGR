from datetime import date

from django.test import override_settings
from django.urls import reverse
from django.utils import timezone

from actividades.models import Actividad, CambioActividad, CupoDiario, Evidencia, Validacion, VersionCorreccion
from actividades.servicios import solicitar_correccion, reenviar_correccion
from indicadores.models import Periodo
from actividades.tests.base import BaseActividades, crear_usuario, imagen_png
from cuentas.validadores import Rol


@override_settings(PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])
class MesaInicioTests(BaseActividades):
    def inicio(self, usuario=None):
        self.client.force_login(usuario or self.delegado)
        return self.client.get(reverse('cuentas:inicio'))

    def test_resumen_y_pendientes_reales_sin_otra_delegacion(self):
        propia = self.crear_evidencia()
        ajeno = crear_usuario('ajeno@example.com', Rol.FUNCIONARIO, self.otra_delegacion, self.cargo)
        extranjera = self.crear_evidencia(self.crear_actividad(funcionario=ajeno, item=self.item_otra_delegacion))
        respuesta = self.inicio()
        self.assertContains(respuesta, 'Resumen de la delegación')
        self.assertContains(respuesta, propia.actividad.codigo)
        self.assertNotContains(respuesta, extranjera.actividad.codigo)
        self.assertContains(respuesta, 'Período actual')

    def test_fecha_ultimo_reenvio_y_orden_desempate(self):
        primera = self.crear_evidencia()
        segunda = self.crear_evidencia()
        primera.rechazar(self.delegado, 'Una')
        primera.corregir(self.funcionario, imagen_png('uno.png'))
        primera.rechazar(self.delegado, 'Dos')
        primera.corregir(self.funcionario, imagen_png('dos.png'))
        respuesta = self.inicio()
        tareas = respuesta.context['mesa']['revisiones']
        self.assertEqual([x['id'] for x in tareas], [segunda.actividad_id, primera.actividad_id])
        ultimo = CambioActividad.objects.filter(actividad=primera.actividad, accion=CambioActividad.Accion.EVIDENCIA_CORREGIDA).latest('registrado_en')
        self.assertEqual(tareas[1]['pending_since'], ultimo.registrado_en)

    def test_aprobada_sin_puntaje_aparece_y_get_no_escribe(self):
        evidencia = self.crear_evidencia()
        evidencia.aprobar(self.delegado)
        modelos = (Actividad, Evidencia, CambioActividad, Validacion, CupoDiario)
        antes = [list(modelo.objects.order_by('pk').values()) for modelo in modelos]
        respuesta = self.inicio()
        self.assertContains(respuesta, 'Decidir puntaje')
        self.assertContains(respuesta, evidencia.actividad.codigo)
        self.assertEqual(antes, [list(modelo.objects.order_by('pk').values()) for modelo in modelos])

    def test_periodo_cerrado_no_es_accionable_y_sin_periodo(self):
        evidencia = self.crear_evidencia()
        self.periodo.abierto = False
        self.periodo.save()
        respuesta = self.inicio()
        self.assertContains(respuesta, 'No hay un período abierto.')
        self.assertContains(respuesta, evidencia.actividad.codigo)
        self.assertContains(respuesta, 'Período cerrado')
        self.assertEqual(respuesta.context['mesa']['revisiones'], [])

    def test_correccion_r8_recibida_aprobada_y_resuelta(self):
        evidencia = self.crear_evidencia()
        evidencia.aprobar(self.delegado)
        actividad = evidencia.actividad
        correccion = solicitar_correccion(self.delegado, actividad.pk, revision=actividad.revision_puntaje, motivo='Aclarar foto')
        respuesta = self.inicio()
        self.assertContains(respuesta, 'Aclarar foto')
        self.assertEqual(respuesta.context['mesa']['revisiones'], [])
        actividad.refresh_from_db()
        campos = ('descripcion', 'accion', 'contacto', 'telefono', 'tipo_declarado', 'beneficiario_declarado')
        datos = {campo: getattr(actividad, campo) for campo in campos}
        reenviar_correccion(self.funcionario, actividad.pk, revision=actividad.revision_puntaje, datos=datos)
        respuesta = self.inicio()
        tarea = respuesta.context['mesa']['revisiones'][0]
        self.assertEqual(tarea['stage'], 'enviada')
        self.assertGreaterEqual(tarea['pending_since'], VersionCorreccion.objects.get(correccion=correccion).creada_en)
        self.assertEqual(self.client.get(tarea['url']).status_code, 200)
        actividad.refresh_from_db()
        evidencia.refresh_from_db()
        evidencia.rechazar(self.delegado, 'Aún falta claridad', revision=actividad.revision_puntaje)
        actividad.refresh_from_db()
        reenviar_correccion(self.funcionario, actividad.pk, revision=actividad.revision_puntaje, datos=datos)
        tarea = self.inicio().context['mesa']['revisiones'][0]
        version = VersionCorreccion.objects.filter(correccion=correccion).latest('creada_en')
        self.assertEqual(VersionCorreccion.objects.filter(correccion=correccion).count(), 2)
        self.assertGreaterEqual(tarea['pending_since'], version.creada_en)
        actividad.refresh_from_db()
        evidencia.refresh_from_db()
        evidencia.aprobar(self.delegado, revision=actividad.revision_puntaje)
        respuesta = self.inicio()
        self.assertEqual(respuesta.context['mesa']['revisiones'][0]['stage'], 'aprobada')
        self.assertEqual(self.client.get(respuesta.context['mesa']['revisiones'][0]['url']).status_code, 200)
        actividad.refresh_from_db()
        actividad.revisar_puntaje(self.delegado, revision=actividad.revision_puntaje, tipo='ejecucion', beneficiario='otro', puntuar=True)
        self.assertEqual(self.inicio().context['mesa']['revisiones'], [])

    def test_desempate_y_fecha_historica_desconocida(self):
        primera, segunda, antigua = self.crear_evidencia(), self.crear_evidencia(), self.crear_evidencia()
        fecha = timezone.now()
        Evidencia.objects.filter(pk__in=[primera.pk, segunda.pk]).update(subida_en=fecha)
        CambioActividad.objects.filter(actividad=antigua.actividad, accion=CambioActividad.Accion.EVIDENCIA_ENTREGADA).update(accion=CambioActividad.Accion.MODIFICADA)
        respuesta = self.inicio()
        tareas = respuesta.context['mesa']['revisiones']
        self.assertEqual([t['id'] for t in tareas], [primera.actividad_id, segunda.actividad_id, antigua.actividad_id])
        self.assertContains(respuesta, 'Fecha histórica de ingreso desconocida')

    def test_periodo_actual_y_pendiente_historico_se_distinguen(self):
        evidencia = self.crear_evidencia()
        self.periodo.abierto = False
        self.periodo.save()
        Periodo.objects.create(nombre='Actual', fecha_inicio=date(2027, 1, 1), fecha_fin=date(2027, 12, 31), abierto=True)
        respuesta = self.inicio()
        self.assertEqual(respuesta.context['conteos']['total'], 0)
        self.assertContains(respuesta, evidencia.actividad.codigo)
        self.assertContains(respuesta, 'Período cerrado')
        self.assertEqual(respuesta.context['mesa']['revisiones'], [])

    def test_asignacion_sin_evidencia_tiene_responsable_y_enlace(self):
        actividad = self.crear_actividad(asignada_por=self.delegado)
        respuesta = self.inicio()
        self.assertContains(respuesta, actividad.codigo)
        self.assertContains(respuesta, 'esperar evidencia del funcionario')
        alerta = respuesta.context['mesa']['alertas'][0]
        self.assertEqual(alerta['owner'], self.funcionario.get_full_name())
        self.assertEqual(self.client.get(alerta['url']).status_code, 200)

    def test_identidad_inactiva_no_obtiene_dashboard(self):
        self.client.force_login(self.delegado)
        self.delegado.is_active = False
        self.delegado.save()
        self.assertNotEqual(self.client.get(reverse('cuentas:inicio')).status_code, 200)

    def test_otros_roles_mantienen_su_inicio(self):
        respuesta = self.inicio(self.funcionario)
        self.assertTemplateUsed(respuesta, 'cuentas/home_funcionario.html')
        self.assertNotIn('mesa', respuesta.context)
