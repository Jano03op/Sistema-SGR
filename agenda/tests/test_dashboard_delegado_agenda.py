"""Contratos HTTP de Agenda, sin depender de sus estructuras de contexto."""
from datetime import datetime, time, timedelta
from unittest.mock import patch

from django.test import override_settings
from django.urls import reverse
from django.utils import timezone

from actividades.models import CambioActividad, CorreccionActividad, Evidencia, Solicitud
from actividades.tests.base import BaseActividades, HOY, crear_usuario
from cuentas.validadores import Rol
from organizacion.models import OrganizacionComunitaria, ReglaAlerta


@override_settings(PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])
class DashboardDelegadoAgendaTests(BaseActividades):
    def setUp(self):
        self.enterContext(patch('django.utils.timezone.localdate', return_value=HOY))
        self.client.force_login(self.delegado)
        self.url = reverse('agenda:dashboard_analitico')

    def abrir(self, **parametros):
        return self.client.get(self.url, {'vista': 'agenda', 'periodo': self.periodo.pk, **parametros})

    def compromiso(self, estado, dias=0, **datos):
        return Solicitud.objects.create(**{
            'funcionario': self.funcionario, 'creador': self.delegado, 'item': self.item,
            'descripcion': 'Descripción privada', 'contacto': 'Contacto privado',
            'estado': estado, 'fecha_limite': HOY + timedelta(days=dias), **datos,
        })

    def indicador(self, respuesta, etiqueta, valor):
        self.assertContains(respuesta, f'<dt>{etiqueta}</dt><dd>{valor}</dd>')

    def fila(self, respuesta, etiqueta, *valores):
        celdas = ''.join(f'<td>{valor}</td>' for valor in valores)
        self.assertContains(respuesta, f'<tr><th scope="row">{etiqueta}</th>{celdas}</tr>', html=True)

    def test_get_navegacion_fuentes_y_periodo_validado(self):
        respuesta = self.abrir(cargo='-1')
        self.assertContains(respuesta, f'<a href="?vista=agenda&amp;periodo={self.periodo.pk}" aria-current="page">Agenda</a>', html=True)
        self.assertContains(respuesta, '<input type="hidden" name="vista" value="agenda">', html=True)
        self.assertNotContains(respuesta, 'name="cargo"')
        for estado in ('evidencia', 'puntaje', 'seguimiento'):
            enlace = reverse('actividades:cola_validacion') + f'?estado={estado}'
            self.assertContains(respuesta, f'href="{enlace}"')
            self.assertEqual(self.client.get(enlace).status_code, 200)
        tubo = reverse('agenda:tubo') + f'?periodo={self.periodo.pk}'
        self.assertContains(respuesta, f'href="{tubo}"')
        self.assertEqual(self.client.get(tubo).status_code, 200)
        self.assertEqual(self.abrir(periodo='-1').status_code, 400)
        self.assertEqual(self.abrir(periodo=self.periodo.pk + 1).status_code, 404)
        self.assertEqual(self.client.post(self.url, {'vista': 'agenda'}).status_code, 405)
        self.client.force_login(self.funcionario)
        self.assertEqual(self.abrir().status_code, 403)

    def test_plazos_y_cierres_incluyen_otros_cargos_no_ajenos_ni_retirados(self):
        estado, origen = Solicitud.Estado, Solicitud.Origen
        ReglaAlerta.objects.update_or_create(tipo=ReglaAlerta.Tipo.POR_VENCER, defaults={
            'dias_anticipacion': 2, 'nombre': 'Ventana de prueba',
            'prioridad': ReglaAlerta.Prioridad.ADVERTENCIA,
        })
        otro = crear_usuario('otro@example.com', Rol.FUNCIONARIO, self.delegacion, self.otro_cargo)
        ajeno = crear_usuario('ajeno@example.com', Rol.FUNCIONARIO, self.otra_delegacion, self.cargo)
        self.compromiso(estado.INGRESADO, -1, origen=origen.EXTERNA_COMUNIDAD,
                        funcionario=otro, item=self.item_otro_cargo)
        self.compromiso(estado.PENDIENTE, origen=origen.INTERNA_MUNICIPAL)
        self.compromiso(estado.EN_PROCESO, 2, origen=origen.INTERNA_MUNICIPAL)
        self.compromiso(estado.POR_VERIFICAR, 3)
        self.compromiso(estado.REALIZADO, actividad=self.crear_actividad(), origen=origen.EXTERNA_COMUNIDAD)
        self.compromiso(estado.REALIZADO, -1, actividad=self.crear_actividad())
        self.compromiso(estado.RETIRADO, -1, origen=origen.EXTERNA_COMUNIDAD)
        self.compromiso(estado.PENDIENTE, -20)
        self.compromiso(estado.PENDIENTE, -1, funcionario=ajeno, item=self.item_otra_delegacion)
        respuesta = self.abrir(cargo=self.cargo.pk, delegacion=self.otra_delegacion.pk, funcionario=ajeno.pk)
        self.indicador(respuesta, 'Compromisos abiertos vencidos', 1)
        self.indicador(respuesta, 'Cierre en plazo', '1 de 2 (50 %)')
        self.fila(respuesta, 'Vencidos', 1, 0, 0, 0, 1)
        self.fila(respuesta, 'Por vencer (0–2 días)', 0, 1, 1, 0, 2)
        self.fila(respuesta, 'En plazo', 0, 0, 0, 1, 1)
        self.fila(respuesta, 'Externa de la comunidad', 1, 1, 2)
        self.fila(respuesta, 'Interna municipal', 2, 0, 2)
        self.fila(respuesta, 'Sin origen registrado', 1, 1, 2)
        self.assertNotContains(respuesta, 'Descripción privada')
        self.periodo.abierto = False
        self.periodo.save(update_fields=['abierto'])
        cerrado = self.abrir()
        self.indicador(cerrado, 'Compromisos abiertos vencidos', 'No aplica')
        self.indicador(cerrado, 'Cierre en plazo', '1 de 2 (50 %)')
        self.fila(cerrado, 'Abiertos registrados', 1, 1, 1, 1, 4)
        self.assertNotContains(cerrado, 'Por vencer (0–2 días)')
        sin_periodo = self.abrir(periodo='')
        self.assertContains(sin_periodo, 'No hay un período seleccionado.')
        self.assertNotContains(sin_periodo, 'Abiertos registrados')

    def test_esperas_miden_entrada_documentada_y_no_fecha_de_actividad(self):
        def instante(dias):
            return timezone.make_aware(datetime.combine(HOY - timedelta(days=dias), time(12)))

        for dias in (0, 2, 3, 7, 8, None):
            evidencia = self.crear_evidencia(self.crear_actividad(fecha=HOY - timedelta(days=10)))
            if dias is not None:
                Evidencia.objects.filter(pk=evidencia.pk).update(subida_en=instante(dias))
                CambioActividad.objects.create(actividad=evidencia.actividad, usuario=self.funcionario,
                                               accion=CambioActividad.Accion.EVIDENCIA_ENTREGADA)
        for dias in (3, None):
            evidencia = self.crear_evidencia()
            Evidencia.objects.filter(pk=evidencia.pk).update(
                estado=Evidencia.Estado.APROBADA, validada_en=instante(dias) if dias is not None else None)
        actividad = self.crear_actividad()
        correccion = CorreccionActividad.objects.create(actividad=actividad, actor=self.delegado,
                                                        motivo='Corregir', foto_original='original.png')
        CorreccionActividad.objects.filter(pk=correccion.pk).update(solicitada_en=instante(8))
        self.crear_actividad(asignada_por=self.delegado)
        respuesta = self.abrir()
        self.indicador(respuesta, 'Evidencias por verificar', 6)
        self.indicador(respuesta, 'Puntajes por decidir', 2)
        self.indicador(respuesta, 'Cierre en plazo', 'No disponible')
        self.fila(respuesta, 'Por verificar evidencia', 2, 2, 1, 1, 6)
        self.fila(respuesta, 'Por decidir puntaje', 0, 1, 0, 1, 2)
        self.fila(respuesta, 'Corrección', 0, 0, 1, 0, 1)
        self.periodo.abierto = False
        self.periodo.save(update_fields=['abierto'])
        cerrado = self.abrir()
        self.indicador(cerrado, 'Evidencias por verificar', 'No aplica')
        self.assertContains(cerrado, '10 registros en la bandeja de revisión para este período cerrado.')
        self.assertNotContains(cerrado, '8+ días')

    def test_top_organizaciones_exige_fk_propia_y_limita_a_cinco(self):
        estado = Solicitud.Estado
        for n in range(6):
            org = OrganizacionComunitaria.objects.create(nombre=f'Organización {n}', delegacion=self.delegacion)
            for _ in range(6 - n):
                self.compromiso(estado.PENDIENTE, -1 if n == 0 else 0, organizacion=org)
        ajena = OrganizacionComunitaria.objects.create(nombre='Organización ajena', delegacion=self.otra_delegacion)
        self.compromiso(estado.PENDIENTE, organizacion=ajena)
        self.compromiso(estado.PENDIENTE, junta_vecinos='Nombre manual')
        self.compromiso(estado.RETIRADO, organizacion=org)
        respuesta = self.abrir()
        self.assertContains(respuesta, '6 organizaciones distintas con compromisos vinculados')
        self.fila(respuesta, 'Organización 0', 6, 6)
        self.fila(respuesta, 'Organización 4', 2, 0)
        for texto in ('Organización 5', 'Organización ajena', 'Nombre manual'):
            self.assertNotContains(respuesta, texto)
