from importlib import import_module
from types import SimpleNamespace

from django.contrib.auth.models import Group
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import TransactionTestCase


class MigracionFelicitacionesTests(TransactionTestCase):
    def test_preserva_permisos_historicos_y_repite_solo_nuevos(self):
        hojas = MigrationExecutor(connection).loader.graph.leaf_nodes()
        anteriores = [('cuentas', '0004_grupos_perfil'), ('organizacion', '0005_reglaalerta')]
        try:
            MigrationExecutor(connection).migrate(anteriores)
            apps = MigrationExecutor(connection).loader.project_state(anteriores).apps
            Grupo = apps.get_model('auth', 'Group')
            delegado = Grupo.objects.get(name='Perfil: Delegado')
            permiso = delegado.permissions.get(codename='perfil_actividades')
            delegado.permissions.remove(permiso)
            ajeno = Grupo.objects.create(name='Histórico ajeno')
            ajeno.permissions.add(permiso)
            antes = set(delegado.permissions.exclude(codename__startswith='perfil_felicitaciones_').values_list('pk', flat=True))
            MigrationExecutor(connection).migrate(hojas)
            delegado = Group.objects.get(name='Perfil: Delegado')
            self.assertFalse(delegado.permissions.filter(pk=permiso.pk).exists())
            self.assertEqual(set(Group.objects.get(pk=ajeno.pk).permissions.values_list('pk', flat=True)), {permiso.pk})
            nuevos = set(delegado.permissions.filter(codename__startswith='perfil_felicitaciones_').values_list('codename', flat=True))
            self.assertEqual(nuevos, {'perfil_felicitaciones_lectura', 'perfil_felicitaciones_creacion'})
            for rol in ('Administrador', 'Coordinador', 'Funcionario'):
                grupo = Group.objects.get(name='Perfil: '+rol)
                self.assertTrue(grupo.permissions.filter(codename='perfil_felicitaciones_lectura').exists())
                self.assertFalse(grupo.permissions.filter(codename='perfil_felicitaciones_creacion').exists())
            crear = import_module('cuentas.migrations.0005_permisos_felicitaciones_reclamos').crear
            apps = MigrationExecutor(connection).loader.project_state(hojas).apps
            crear(apps, SimpleNamespace(connection=connection))
            crear(apps, SimpleNamespace(connection=connection))
            self.assertEqual(set(delegado.permissions.exclude(codename__startswith='perfil_felicitaciones_').values_list('pk', flat=True)), antes)
            self.assertFalse(delegado.permissions.filter(pk=permiso.pk).exists())
        finally:
            MigrationExecutor(connection).migrate(hojas)

    def test_post_flush_provee_perfiles_nuevos(self):
        from django.core.management import call_command
        call_command('flush', verbosity=0, interactive=False)
        for rol in ('Administrador', 'Coordinador', 'Delegado', 'Funcionario'):
            grupo = Group.objects.get(name='Perfil: '+rol)
            self.assertTrue(grupo.permissions.filter(codename='perfil_felicitaciones_lectura').exists())
            self.assertEqual(grupo.permissions.filter(codename='perfil_felicitaciones_creacion').exists(), rol == 'Delegado')
