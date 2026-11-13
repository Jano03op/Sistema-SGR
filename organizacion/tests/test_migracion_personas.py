import hashlib

from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import TransactionTestCase, override_settings

from cuentas.models import Usuario
from cuentas.validadores import Rol
from organizacion.models import (
    AsignacionDirectiva,
    OrganizacionComunitaria,
    Persona,
    RegistroAuditoria,
)

MIGRACION_ANTERIOR = [('organizacion', '0009_personas_directiva')]
MIGRACION_PERSONAS = [('organizacion', '0010_persona_asignaciondirectiva_registroauditoria')]


@override_settings(PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])
class MigracionPersonasTests(TransactionTestCase):
    """La migración preserva la directiva existente sin inventar RUT ni fusionar nombres (S1, L9)."""

    def test_preserva_directiva_sin_inventar_rut_ni_fusionar_nombres(self):
        self.assertEqual(connection.vendor, 'sqlite')
        executor = MigrationExecutor(connection)
        esquema_completo = executor.loader.graph.leaf_nodes()
        try:
            executor.migrate(MIGRACION_ANTERIOR)
            apps = executor.loader.project_state(MIGRACION_ANTERIOR).apps
            Delegacion = apps.get_model('organizacion', 'Delegacion')
            Organizacion = apps.get_model('organizacion', 'OrganizacionComunitaria')
            PersonaDirectiva = apps.get_model('organizacion', 'PersonaDirectiva')
            norte = Delegacion.objects.create(nombre='Norte', activa=True)
            junta = Organizacion.objects.create(
                nombre='Junta Norte', clave_nombre=hashlib.sha256(b'junta norte').hexdigest(),
                delegacion_id=norte.pk, activa=True)
            club = Organizacion.objects.create(
                nombre='Club Sur', clave_nombre=hashlib.sha256(b'club sur').hexdigest(),
                delegacion_id=norte.pk, activa=True)
            PersonaDirectiva.objects.create(organizacion_id=junta.pk, cargo='presidente',
                                            nombre='Ana Pérez', telefono='+56911111111', email='')
            PersonaDirectiva.objects.create(organizacion_id=club.pk, cargo='presidente',
                                            nombre='Ana Pérez', telefono='', email='ana@ejemplo.cl')
            PersonaDirectiva.objects.create(organizacion_id=junta.pk, cargo='tesorero',
                                            nombre='Luis Soto', telefono='221234567', email='')

            MigrationExecutor(connection).migrate(MIGRACION_PERSONAS)
            apps = MigrationExecutor(connection).loader.project_state(MIGRACION_PERSONAS).apps
            Persona = apps.get_model('organizacion', 'Persona')
            Asignacion = apps.get_model('organizacion', 'AsignacionDirectiva')
            Auditoria = apps.get_model('organizacion', 'RegistroAuditoria')

            personas = list(Persona.objects.order_by('pk'))
            self.assertEqual(len(personas), 3, 'cada registro de directiva conserva su persona')
            self.assertEqual([(p.nombre, p.telefono, p.email, p.rut, p.preservada) for p in personas],
                             [('Ana Pérez', '+56911111111', '', '', True),
                              ('Ana Pérez', '', 'ana@ejemplo.cl', '', True),
                              ('Luis Soto', '221234567', '', '', True)])
            self.assertEqual(Persona.objects.filter(nombre='Ana Pérez').count(), 2,
                             'los nombres iguales no se fusionan')
            asignaciones = list(Asignacion.objects.order_by('pk'))
            self.assertEqual(
                [(a.persona_id, a.organizacion_id, a.cargo, a.tipo, a.fecha_inicio,
                  a.fecha_termino_prevista, a.fecha_termino_efectiva, a.preservada) for a in asignaciones],
                [(personas[0].pk, junta.pk, 'presidente', 'titular', None, None, None, True),
                 (personas[1].pk, club.pk, 'presidente', 'titular', None, None, None, True),
                 (personas[2].pk, junta.pk, 'tesorero', 'titular', None, None, None, True)])
            self.assertEqual(PersonaDirectiva.objects.count(), 3,
                             'la tabla que usa la interfaz actual no se modifica')
            preservaciones = Auditoria.objects.filter(accion='preservacion')
            self.assertEqual(preservaciones.count(), 3)
            self.assertEqual(set(preservaciones.values_list('modelo', flat=True)), {'persona'})
            self.assertFalse(preservaciones.exclude(actor_id=None).exists())
            for registro in preservaciones:
                self.assertEqual(registro.detalle['origen'], 'persona_directiva')
                self.assertIn(registro.detalle['origen_id'],
                              list(PersonaDirectiva.objects.values_list('pk', flat=True)))

            # El esquema actual mantiene la interfaz existente operativa hasta T2.
            MigrationExecutor(connection).migrate(esquema_completo)
            self.assertEqual(Persona.objects.count(), 3)
            self.assertEqual(Persona.objects.filter(rut='').count(), 3)
            self.assertEqual(AsignacionDirectiva.objects.filter(tipo='titular').count(), 3)
            self.assertEqual(RegistroAuditoria.objects.filter(accion='preservacion').count(), 3)
            self.assertEqual(OrganizacionComunitaria.objects.count(), 2)
            admin = Usuario.objects.create_user(
                email='admin@ejemplo.cl', password='Clave!Prueba873',
                first_name='Ana', last_name='Prueba', rol=Rol.ADMINISTRADOR)
            self.client.force_login(admin)
            respuesta = self.client.get(f'/organizacion/comunitarias/{junta.pk}/')
            self.assertEqual(respuesta.status_code, 200)
            for texto in ('Ana Pérez', '+56911111111', 'Luis Soto', '221234567', 'Tesorero'):
                self.assertContains(respuesta, texto)
        finally:
            MigrationExecutor(connection).migrate(esquema_completo)
