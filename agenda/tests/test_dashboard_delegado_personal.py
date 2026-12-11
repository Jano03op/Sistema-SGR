"""Contratos HTTP de la vista de funcionarios del dashboard del delegado."""
from datetime import date, timedelta
from unittest.mock import patch

from django.test import override_settings
from django.urls import reverse

from actividades.models import Evidencia, Solicitud
from actividades.tests.base import BaseActividades, HOY, crear_asignacion, crear_usuario, imagen_png
from actividades.validadores import ATENCION_NO_DELEGADA, EJECUCION
from cuentas.models import Ausencia
from cuentas.validadores import Rol
from indicadores.models import Periodo
from organizacion.models import FelicitacionReclamo


@override_settings(PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])
class DashboardDelegadoPersonalTests(BaseActividades):
    def setUp(self):
        self.enterContext(patch('django.utils.timezone.localdate', return_value=HOY))
        self.url = reverse('agenda:dashboard_analitico')

    def abrir(self, **parametros):
        self.client.force_login(self.delegado)
        return self.client.get(self.url, {'vista': 'funcionarios', **parametros})

    def test_navegacion_conserva_el_periodo_y_acota_el_cargo_al_equipo(self):
        parametros = {'periodo': self.periodo.pk, 'cargo': self.cargo.pk}
        alcance = f'periodo={self.periodo.pk}&amp;cargo={self.cargo.pk}'
        self.client.force_login(self.delegado)
        metas = self.client.get(self.url, parametros)
        self.assertContains(metas, f'href="?vista=funcionarios&amp;{alcance}"')
        personal = self.abrir(**parametros)
        self.assertContains(personal, '<h2 id="dashboard-personal">Funcionarios</h2>', html=True)
        self.assertContains(personal, f'href="?{alcance}"')
        self.assertContains(personal, 'aria-current="page"')
        self.assertContains(personal, '<input type="hidden" name="vista" value="funcionarios">', html=True)
        self.assertContains(personal, f'href="?vista=agenda&amp;periodo={self.periodo.pk}"')
        self.assertNotContains(personal, f'href="?vista=agenda&amp;{alcance}"')

    def test_actividad_y_rechazo_usan_sus_denominadores(self):
        crear_asignacion(self.funcionario, self.item)
        acreditada = self.crear_actividad(puntuar=True, tipo_confirmado=EJECUCION,
                                          beneficiario_confirmado=ATENCION_NO_DELEGADA)
        for estado, actividad in ((Evidencia.Estado.APROBADA, acreditada),
                                  (Evidencia.Estado.APROBADA, self.crear_actividad()),
                                  (Evidencia.Estado.RECHAZADA, self.crear_actividad()),
                                  (Evidencia.Estado.PENDIENTE, self.crear_actividad())):
            evidencia = self.crear_evidencia(actividad)
            evidencia.estado = estado
            evidencia.save(update_fields=['estado'])
        self.crear_actividad()
        colega = crear_usuario('sin-decision@example.com', Rol.FUNCIONARIO, self.delegacion, self.cargo)
        self.crear_evidencia(self.crear_actividad(funcionario=colega))
        respuesta = self.abrir(metrica='rechazo')
        self.assertContains(respuesta, '<td>5</td><td>2</td><td>1</td><td>1</td><td>1</td>', html=True)
        self.assertContains(respuesta, '<td>1 de 3 (33 %)</td><td>1</td>', html=True)
        self.assertContains(respuesta, '<td>Sin decisiones</td><td>0</td>', html=True)
        self.assertContains(respuesta, '<option value="rechazo" selected>Tasa de rechazo</option>', html=True)
        volumen = self.abrir(persona=self.funcionario.pk)
        for etiqueta in ('Aprobadas', 'Pendientes', 'Rechazadas', 'Sin evidencia'):
            self.assertContains(volumen, f'<li class="dashboard-evidencia-{etiqueta.lower().replace(" ", "-")}">{etiqueta}</li>', html=True)
        self.assertContains(volumen, 'aria-label="Aprobadas: 2; Pendientes: 1; Rechazadas: 1; Sin evidencia: 1"')
        self.assertContains(volumen, 'class="dashboard-evidencia-aprobadas" style="--cantidad: 2"')
        for texto in ('Disponibilidad y calidad', 'Avance por meta asignada', 'Conversión de actividades',
                      'Perfil operativo', '1 de 1 acreditadas', '5 (100 %)', '2 (40 %)', '1 (20 %)',
                      'Base de metas: 100 %', 'Ajuste: 0 puntos'):
            self.assertContains(volumen, texto)

    def test_compromisos_por_fecha_limite_hoy_no_esta_vencido_y_retirados_no_suman(self):
        estado = Solicitud.Estado
        actividad = self.crear_actividad()
        casos = [(estado.REALIZADO, self.periodo.fecha_inicio, actividad),
                 (estado.PENDIENTE, HOY - timedelta(days=1), None),
                 (estado.EN_PROCESO, HOY, None),
                 (estado.RETIRADO, HOY - timedelta(days=1), None),
                 (estado.PENDIENTE, self.periodo.fecha_fin + timedelta(days=1), None)]
        for situacion, plazo, cierre in casos:
            Solicitud.objects.create(funcionario=self.funcionario, creador=self.delegado,
                                     item=self.item, descripcion='Compromiso', contacto='Vecino',
                                     fecha_limite=plazo, estado=situacion, actividad=cierre)
        respuesta = self.abrir(persona=self.funcionario.pk)
        self.assertContains(respuesta, '<td>1 de 3 (33 %)</td><td>1</td><td>1</td><td>1</td>', html=True)
        for texto in ('Realizados en plazo: 0', 'Realizados fuera de plazo: 1', 'Abiertos no vencidos: 1',
                      'Abiertos vencidos: 1', 'Retirados: 1'):
            self.assertContains(respuesta, texto)
        self.periodo.abierto = False
        self.periodo.save(update_fields=['abierto'])
        self.assertContains(self.abrir(periodo=self.periodo.pk),
                            '<td>1 de 3 (33 %)</td><td>2</td><td>—</td><td>1</td>', html=True)

    def test_detalle_autorizado_distingue_sin_meta_de_meta_ajustada_a_cero(self):
        cerrado = Periodo.objects.create(nombre='Septiembre', fecha_inicio=date(2026, 9, 1),
                                        fecha_fin=date(2026, 9, 30), abierto=False)
        colega = crear_usuario('sin-meta@example.com', Rol.FUNCIONARIO, self.delegacion, self.cargo)
        crear_asignacion(self.funcionario, self.item, periodo=cerrado, objetivo=5)
        Ausencia.objects.create(funcionario=self.funcionario, fecha_inicio=cerrado.fecha_inicio,
                                dias=30, registrado_por=self.delegado, motivo=Ausencia.Motivo.VACACIONES)
        FelicitacionReclamo.objects.create(tipo='felicitacion', fecha=cerrado.fecha_inicio,
            asunto='Asunto privado', descripcion='Detalle privado', procedencia='Vecino',
            respaldo=imagen_png('respaldo.png'), funcionario=self.funcionario, delegacion=self.delegacion,
            creado_por=self.delegado)
        alcance = f'vista=funcionarios&amp;periodo={cerrado.pk}&amp;cargo={self.cargo.pk}&amp;metrica=puntuables'
        filtros = {'periodo': cerrado.pk, 'cargo': self.cargo.pk, 'metrica': 'puntuables'}
        sin_seleccion = self.abrir(**filtros)
        for persona in (self.funcionario, colega):
            self.assertContains(sin_seleccion, f'href="?{alcance}&amp;persona={persona.pk}"')
        self.assertNotContains(sin_seleccion, 'id="dashboard-persona-contexto"')
        self.assertContains(sin_seleccion, '22 días hábiles de ausencia', count=1)
        self.assertContains(sin_seleccion, 'Sin meta asignada', count=1)
        respuesta = self.abrir(**filtros, persona=self.funcionario.pk)
        self.assertContains(respuesta, 'id="dashboard-persona-contexto"', count=1)
        self.assertContains(respuesta, f'<input type="hidden" name="persona" value="{self.funcionario.pk}">', html=True)
        self.assertNotContains(respuesta, '<details')
        for texto in ('Meta ajustada: 0', 'Días hábiles de ausencia: 22 · 0 de 22 días hábiles disponibles',
                      'Felicitaciones: 1 · Reclamos: 0', 'Resultado individual: 10 %'):
            self.assertContains(respuesta, texto, count=1)
        for texto in ('Vacaciones', 'Asunto privado', 'Detalle privado',
                      reverse('agenda:funcionario_detalle', args=[colega.pk])):
            self.assertNotContains(respuesta, texto)
        perfil = reverse('agenda:funcionario_detalle', args=[self.funcionario.pk]) + f'?periodo={cerrado.pk}'
        self.assertContains(respuesta, f'href="{perfil}"', count=1)
        self.assertEqual(self.client.get(perfil).status_code, 200)
        sin_meta = self.abrir(**filtros, persona=colega.pk)
        self.assertContains(sin_meta, 'Sin meta asignada; no equivale a 0 %.')
        self.assertContains(sin_meta, 'Días hábiles de ausencia: 0 · 22 de 22 días hábiles disponibles')
        self.assertNotContains(sin_meta, f'href="{perfil}"')

    def test_ordena_por_metrica_con_empates_estables_y_tasas_ausentes_al_final(self):
        for nombre, estado in (('Alicia', None), ('Beatriz', Evidencia.Estado.APROBADA),
                               ('Carla', Evidencia.Estado.RECHAZADA), ('Diana', Evidencia.Estado.RECHAZADA)):
            persona = crear_usuario(f'{nombre}@example.com', Rol.FUNCIONARIO, self.delegacion, self.cargo)
            persona.first_name = nombre
            persona.save(update_fields=['first_name'])
            if estado is not None:
                evidencia = self.crear_evidencia(self.crear_actividad(funcionario=persona))
                evidencia.estado = estado
                evidencia.save(update_fields=['estado'])
        respuesta = self.abrir(metrica='rechazo')
        self.assertEqual(respuesta.status_code, 200)
        grafico = respuesta.text.split('id="dashboard-personal-grafico"', 1)[1].split('</ul>', 1)[0]
        posiciones = [grafico.index(f'{nombre} Funcionario') for nombre in ('Carla', 'Diana', 'Beatriz', 'Alicia')]
        self.assertEqual(posiciones, sorted(posiciones))

    def test_solo_equipo_activo_propio_y_cargo_seleccionado(self):
        for nombre, delegacion, cargo, activo in (
            ('Ajeno', self.otra_delegacion, self.cargo, True),
            ('Inactivo', self.delegacion, self.cargo, False),
            ('OtroCargo', self.delegacion, self.otro_cargo, True),
        ):
            persona = crear_usuario(f'{nombre}@example.com', Rol.FUNCIONARIO, delegacion, cargo)
            persona.first_name, persona.is_active = nombre, activo
            persona.save(update_fields=['first_name', 'is_active'])
            if nombre == 'Ajeno':
                ajeno = persona
            elif nombre == 'OtroCargo':
                otro_cargo = persona
            else:
                inactivo = persona
        self.crear_actividad(funcionario=ajeno, item=self.item_otra_delegacion)
        respuesta = self.abrir(cargo=self.cargo.pk, persona=ajeno.pk, delegacion=self.otra_delegacion.pk)
        self.assertContains(respuesta, 'La persona seleccionada no está disponible en este alcance.')
        for no_autorizado in (ajeno, otro_cargo, inactivo):
            fuera = self.abrir(cargo=self.cargo.pk, persona=no_autorizado.pk)
            self.assertNotContains(fuera, 'id="dashboard-persona-contexto"')
            self.assertNotContains(fuera, f'persona={no_autorizado.pk}')
            self.assertNotContains(fuera, reverse('agenda:funcionario_detalle', args=[no_autorizado.pk]))
        self.assertContains(respuesta, self.funcionario.get_full_name())
        self.assertContains(respuesta, '<td>0</td><td>0</td><td>0</td><td>0</td><td>0</td>', html=True)
        for nombre in ('Ajeno', 'Inactivo', 'OtroCargo'):
            self.assertNotContains(respuesta, nombre)
        self.assertNotContains(respuesta, reverse('agenda:funcionario_detalle', args=[ajeno.pk]))
        self.assertEqual(self.abrir(cargo='-1').status_code, 400)
        self.assertEqual(self.abrir(periodo=self.periodo.pk + 1).status_code, 404)
        self.assertContains(self.abrir(cargo=self.otro_cargo.pk + 1),
                            'Algunos filtros ya no están disponibles')

    def test_vista_no_amplia_acceso_por_rol(self):
        for user in (self.funcionario, self.coordinador, self.administrador):
            with self.subTest(rol=user.rol):
                self.client.force_login(user)
                self.assertEqual(self.client.get(self.url, {'vista': 'funcionarios'}).status_code, 403)
