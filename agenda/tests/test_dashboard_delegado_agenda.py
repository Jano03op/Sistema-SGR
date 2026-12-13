"""Contratos HTTP de Agenda, sin depender de sus estructuras de contexto."""
from datetime import date, datetime, time, timedelta
from re import escape
from unittest.mock import patch

from django.test import override_settings
from django.urls import reverse
from django.utils import timezone

from actividades.models import (
    Actividad, CambioActividad, CorreccionActividad, Evidencia, Solicitud)
from actividades.tests.base import BaseActividades, HOY, crear_usuario
from cuentas.validadores import Rol
from indicadores.models import Periodo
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
        self.assertRegex(respuesta.text, rf'<dt>{escape(etiqueta)}</dt>\s*<dd(?: class="[\w -]+")?>(?:<a [^>]*>)?{escape(str(valor))}(?:</a>)?</dd>')

    def grafico(self, respuesta, etiqueta, *segmentos):
        datos = '; '.join(f'{nombre} {valor}' for nombre, valor in segmentos)
        total = sum(valor for _, valor in segmentos)
        self.assertContains(respuesta, f'aria-label="{etiqueta}: {datos}; total {total}"')

    def instante(self, dias):
        return timezone.make_aware(datetime.combine(HOY - timedelta(days=dias), time(12)))

    def creada_en(self, compromiso, fecha):
        Solicitud.objects.filter(pk=compromiso.pk).update(
            creada_en=timezone.make_aware(datetime.combine(fecha, time(12))))

    def decidir(self, actividad, estado=Evidencia.Estado.APROBADA, validada=None, puntuar=None):
        evidencia = self.crear_evidencia(actividad)
        Evidencia.objects.filter(pk=evidencia.pk).update(estado=estado, validada_en=validada)
        if puntuar is not None:
            Actividad.objects.filter(pk=actividad.pk).update(puntuar=puntuar)
        return actividad

    def correccion(self, actividad, **estado):
        fila = CorreccionActividad.objects.create(actividad=actividad, actor=self.delegado,
                                                  motivo='Corregir', foto_original='original.png')
        CorreccionActividad.objects.filter(pk=fila.pk).update(**estado)
        return fila

    def test_get_navegacion_fuentes_y_periodo_validado(self):
        respuesta = self.abrir(cargo='-1')
        self.assertContains(respuesta, f'<a href="?vista=agenda&amp;periodo={self.periodo.pk}" aria-current="page">Agenda</a>', html=True)
        self.assertContains(respuesta, '<input type="hidden" name="vista" value="agenda">', html=True)
        self.assertNotContains(respuesta, 'name="cargo"')
        revision = reverse('actividades:cola_validacion')
        self.assertContains(respuesta, f'href="{revision}?estado=evidencia"')
        self.assertContains(respuesta, f'href="{revision}?estado=puntaje"')
        self.assertContains(respuesta, f'href="{revision}"')
        self.assertContains(respuesta, 'data-metas-reactivo')
        self.assertNotContains(respuesta, 'aria-label="Limpiar filtros"')
        self.assertNotContains(respuesta, 'name="cargo"')
        self.assertContains(respuesta, 'class="empty"')
        tubo = reverse('agenda:tubo') + f'?periodo={self.periodo.pk}'
        self.assertContains(respuesta, f'href="{tubo}"')
        self.assertEqual(self.client.get(tubo).status_code, 200)
        self.assertEqual(self.abrir(periodo='-1').status_code, 400)
        self.assertEqual(self.abrir(periodo=self.periodo.pk + 1).status_code, 404)
        self.assertEqual(self.client.post(self.url, {'vista': 'agenda'}).status_code, 405)
        self.client.force_login(self.funcionario)
        self.assertEqual(self.abrir().status_code, 403)

    def test_orden_tarjetas_y_flujo_semanal_interactivo(self):
        creada = self.compromiso(Solicitud.Estado.INGRESADO)
        self.creada_en(creada, date(2026, 10, 2))
        cerrada = self.compromiso(Solicitud.Estado.REALIZADO,
                                  actividad=self.crear_actividad(fecha=date(2026, 10, 13)))
        self.creada_en(cerrada, date(2026, 9, 10))
        respuesta = self.abrir()
        texto = respuesta.text
        orden = ('Creadas vs. cerradas por semana', 'Compromisos abiertos por plazo y estado',
                 'Tiempo en espera por etapa', 'Origen y organizaciones',
                 'Compromisos por estado y decisión')
        posiciones = [texto.index(nombre) for nombre in orden]
        self.assertEqual(posiciones, sorted(posiciones))
        # Serie real: una creada en la semana del 28/9 y un cierre en la del 12/10.
        self.assertContains(respuesta, 'points="28,20 240,180 452,180"')
        self.assertContains(respuesta, 'points="28,180 240,180 452,20"')
        self.assertContains(respuesta, 'tabindex="0"', count=6)
        self.assertContains(respuesta, '<title>Semana del 28/9: 1 creadas</title>')
        self.assertContains(respuesta, 'aria-label="Semana del 28/9: 1 creadas"')
        self.assertContains(respuesta, 'aria-label="Semana del 12/10: 1 cerradas"')
        resumen = 'Creadas &gt; cerradas en 1 de 3 semanas: neto +0.'
        self.assertContains(respuesta, resumen, count=2)
        self.assertContains(respuesta, 'no es un inventario del pendiente histórico')
        self.assertContains(respuesta, '>28/9<')
        self.assertContains(respuesta, '>5/10<')
        self.assertContains(respuesta, '>12/10<')
        self.assertNotContains(respuesta, '<table')

    def test_periodo_futuro_no_dibuja_semanas_ni_puntos(self):
        futuro = Periodo.objects.create(nombre='Futuro', fecha_inicio=date(2027, 1, 1),
                                        fecha_fin=date(2027, 3, 31), abierto=True)
        respuesta = self.abrir(periodo=futuro.pk)
        self.assertContains(respuesta, 'Sin semanas en el período seleccionado.')
        self.assertNotContains(respuesta, 'tabindex="0"')
        self.assertContains(respuesta, 'Sin compromisos con fecha límite en el período seleccionado.')

    def test_estado_y_decision_renderizan_leyendas_y_espera(self):
        aprobado = self.decidir(self.crear_actividad(puntuar=True, tipo_confirmado='ejecucion',
                                                     beneficiario_confirmado='otro'))
        por_corregir = self.crear_actividad()
        self.decidir(por_corregir, validada=self.instante(9))
        self.correccion(por_corregir, solicitada_en=self.instante(5))
        self.compromiso(Solicitud.Estado.REALIZADO, actividad=aprobado)
        self.compromiso(Solicitud.Estado.REALIZADO, actividad=por_corregir)
        self.compromiso(Solicitud.Estado.INGRESADO)
        respuesta = self.abrir()
        self.assertContains(respuesta,
                            'aria-label="Estado de trabajo: Ingresado 1; Pendiente 0; En proceso 0; '
                            'Realizado 2; total 3"')
        self.assertContains(respuesta, '3 compromisos del período')
        self.assertContains(respuesta, 'Ingresado: <strong>33 % (1)</strong>')
        self.assertContains(respuesta, 'Por verificar se cuenta dentro de En proceso.')
        self.assertContains(respuesta,
                            'aria-label="Decisión sobre los realizados: Aprobado 1; A corregir 1; '
                            'Rechazado 0; Por decidir 0; total 2"')
        self.assertContains(respuesta, 'mediana 5 d · más antigua 5 d')
        self.assertContains(respuesta, 'Aprobado: <strong>50 % (1)</strong>')
        self.assertContains(respuesta,
                            'La evidencia aprobada no es una decisión: solo el puntaje explícito cuenta.')
        self.assertContains(respuesta, 'class="agenda-cifra"', count=4)

    def test_decision_sin_realizados_muestra_encabezado_leyendas_en_cero_sin_barra(self):
        # Solo un ingresado propio: el estado tiene datos, la decisión queda vacía.
        self.compromiso(Solicitud.Estado.INGRESADO)
        respuesta = self.abrir()
        texto = respuesta.text
        self.assertLess(texto.index('Estado de trabajo'), texto.index('Decisión sobre los realizados'))
        self.assertContains(respuesta, 'Sin compromisos realizados en el período.')
        self.assertContains(respuesta, 'Aprobado: <strong>0 % (0)</strong>')
        self.assertContains(respuesta, 'Por decidir: <strong>0 % (0)</strong>')
        # Sin barras ficticias al 100 % en la tarjeta de decisión.
        decision = texto[texto.index('Decisión sobre los realizados'):]
        self.assertNotIn('width: 100%', decision[:decision.index('</section>')])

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
        self.compromiso(estado.PENDIENTE, 7, origen=origen.INTERNA_MUNICIPAL)
        self.compromiso(estado.INGRESADO, 8, origen=origen.INTERNA_MUNICIPAL)
        self.compromiso(estado.REALIZADO, actividad=self.crear_actividad(), origen=origen.EXTERNA_COMUNIDAD)
        self.compromiso(estado.REALIZADO, -1, actividad=self.crear_actividad())
        self.compromiso(estado.RETIRADO, -1, origen=origen.EXTERNA_COMUNIDAD)
        self.compromiso(estado.PENDIENTE, -20)
        self.compromiso(estado.PENDIENTE, -1, funcionario=ajeno, item=self.item_otra_delegacion)
        respuesta = self.abrir(cargo=self.cargo.pk, delegacion=self.otra_delegacion.pk, funcionario=ajeno.pk)
        self.indicador(respuesta, 'Compromisos vencidos', 1)
        self.indicador(respuesta, 'Cierre en plazo', '50 %')
        self.assertContains(respuesta, '1 de 2 con cierre en plazo')
        texto = respuesta.text
        def por_plazo(nombre, conteos, pagina=respuesta):
            estados = ('Ingresado', 'Pendiente', 'En proceso', 'Por verificar')
            self.grafico(pagina, nombre, *zip(estados, conteos))
        por_plazo('Vencido', (1, 0, 0, 0))
        por_plazo('Por vencer (0–7 días)', (0, 2, 1, 1))
        por_plazo('En plazo', (1, 0, 0, 0))
        self.grafico(respuesta, 'Por origen',
                     ('Externa comunidad', 2), ('Interna municipal', 4), ('Sin origen registrado', 2))
        self.assertContains(respuesta, 'Externa comunidad: <strong>25 % (2)</strong>')
        self.assertContains(respuesta, 'Interna municipal: <strong>50 % (4)</strong>')
        self.assertContains(respuesta, '1 retirado aparte')
        self.assertLess(texto.index('Origen y organizaciones'),
                        texto.index('aria-label="Por origen:'))
        self.assertNotContains(respuesta, 'Estado del período')
        self.assertNotContains(respuesta, 'Descripción privada')
        self.periodo.abierto = False
        self.periodo.save(update_fields=['abierto'])
        cerrado = self.abrir()
        self.indicador(cerrado, 'Compromisos vencidos', '—')
        self.indicador(cerrado, 'Cierre en plazo', '50 %')
        por_plazo('Abiertos registrados', (2, 2, 1, 1), cerrado)
        self.assertNotContains(cerrado, 'Hoy o próximos 7 días')
        sin_periodo = self.abrir(periodo='')
        self.assertContains(sin_periodo, 'No hay un período seleccionado.')
        self.assertNotContains(sin_periodo, 'Abiertos registrados')

    def test_esperas_muestran_mediana_marca_maximo_y_desconocidos(self):
        for dias in (0, 2, 3, 7, 8, None):
            evidencia = self.crear_evidencia(self.crear_actividad(fecha=HOY - timedelta(days=10)))
            if dias is not None:
                Evidencia.objects.filter(pk=evidencia.pk).update(subida_en=self.instante(dias))
                CambioActividad.objects.create(actividad=evidencia.actividad, usuario=self.funcionario,
                                               accion=CambioActividad.Accion.EVIDENCIA_ENTREGADA)
        for dias in (3, None):
            evidencia = self.crear_evidencia()
            Evidencia.objects.filter(pk=evidencia.pk).update(
                estado=Evidencia.Estado.APROBADA,
                validada_en=self.instante(dias) if dias is not None else None)
        self.correccion(self.crear_actividad(), solicitada_en=self.instante(8))
        self.crear_actividad(asignada_por=self.delegado)
        respuesta = self.abrir()
        self.indicador(respuesta, 'Por verificar', 6)
        self.indicador(respuesta, 'Puntaje pendiente', 2)
        self.assertContains(respuesta, 'mediana 3 d · más antigua 8 d · 1 sin fecha fiable')
        self.assertContains(respuesta, 'mediana 3 d · más antigua 3 d · 1 sin fecha fiable')
        self.assertContains(respuesta, 'mediana 8 d · más antigua 8 d')
        self.assertContains(respuesta, 'aria-label="Por verificar: 6 casos, mediana 3 días, más antiguo 8 días"')
        self.assertContains(respuesta, 'width: 38%', count=2)
        self.assertContains(respuesta, 'left: 38%', count=1)
        self.assertContains(respuesta, 'left: 100%', count=2)
        self.assertNotContains(respuesta, '0–2 días')
        self.periodo.abierto = False
        self.periodo.save(update_fields=['abierto'])
        cerrado = self.abrir()
        self.indicador(cerrado, 'Por verificar', '—')
        self.assertContains(cerrado, '10 registros en la bandeja de revisión para este período cerrado.')
        self.assertNotContains(cerrado, 'mediana')

    def test_esperas_sin_fecha_fiable_no_inventan_mediana(self):
        self.crear_evidencia(self.crear_actividad(fecha=HOY - timedelta(days=10)))
        respuesta = self.abrir()
        self.assertContains(respuesta, 'aria-label="Por verificar: 1 caso, sin fecha fiable"')
        self.assertContains(respuesta, '1 sin fecha fiable')
        self.assertNotContains(respuesta, 'mediana')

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
        self.assertContains(respuesta, '(6 venc.)')
        self.assertContains(respuesta, 'Otra organización')
        self.assertContains(respuesta, '1 gestión')
        self.assertContains(respuesta, 'aria-label="Organización 0: 6 compromisos, 6 vencidos"')
        self.assertContains(respuesta, 'aria-label="Organización 4: 2 compromisos"')
        for texto in ('Organización 5', 'Organización ajena', 'Nombre manual'):
            self.assertNotContains(respuesta, texto)
