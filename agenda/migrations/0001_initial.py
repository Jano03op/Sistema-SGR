import django.db.models.deletion
import django.utils.timezone
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ('actividades', '0003_actividad_asignada_por'),
        ('indicadores', '0001_initial'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='DatosActividad',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('desactivada', models.BooleanField(default=False)),
                ('nota_evidencia', models.CharField(blank=True, max_length=255)),
                ('actividad', models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name='datos_agenda', to='actividades.actividad')),
            ],
            options={
                'verbose_name': 'datos de actividad de la agenda',
                'verbose_name_plural': 'datos de actividades de la agenda',
            },
        ),
        migrations.CreateModel(
            name='ConfirmacionMetas',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('confirmado_en', models.DateTimeField(default=django.utils.timezone.now)),
                ('pauta', models.JSONField(default=list)),
                ('funcionario', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='confirmaciones_metas', to=settings.AUTH_USER_MODEL)),
                ('periodo', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='confirmaciones_metas', to='indicadores.periodo')),
            ],
        ),
        migrations.CreateModel(
            name='Aviso',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('mensaje', models.CharField(max_length=255)),
                ('tipo', models.CharField(choices=[('warning', 'Advertencia'), ('info', 'Información'), ('danger', 'Alerta')], default='info', max_length=10)),
                ('creado', models.DateTimeField(default=django.utils.timezone.now)),
                ('leido', models.BooleanField(default=False)),
                ('actividad', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='avisos_agenda', to='actividades.actividad')),
                ('destinatario', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='avisos_agenda', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'ordering': ['-creado', '-id'],
            },
        ),
        migrations.AddConstraint(
            model_name='confirmacionmetas',
            constraint=models.UniqueConstraint(fields=('funcionario', 'periodo'), name='agenda_confirmacion_unica'),
        ),
        migrations.AddIndex(
            model_name='aviso',
            index=models.Index(fields=['destinatario', 'leido', 'creado'], name='agenda_aviso_dest_idx'),
        ),
    ]
