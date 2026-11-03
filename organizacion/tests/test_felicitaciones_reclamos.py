from datetime import date
from unittest.mock import patch

from django.contrib.auth.models import Group
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase, override_settings
from django.urls import reverse

from actividades.models import Actividad, CupoDiario, Solicitud
from actividades.tests.base import BaseActividades
from cuentas.models import Usuario
from cuentas.validadores import Rol
from organizacion.felicitaciones_reclamos import crear
from organizacion.models import Cargo, Delegacion, FelicitacionReclamo


@override_settings(PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])
class FelicitacionesReclamosTests(TestCase):
    lista = '/organizacion/felicitaciones-reclamos/'
    nueva = lista + 'nueva/'

    def setUp(self):
        self.norte = Delegacion.objects.create(nombre='Norte')
        self.sur = Delegacion.objects.create(nombre='Sur')
        self.cargo = Cargo.objects.create(nombre='Gestor')
        self.delegado = self.usuario('delegado', Rol.DELEGADO, self.norte)
        self.otro = self.usuario('otro', Rol.DELEGADO, self.sur)
        self.funcionario = self.usuario('funcionario', Rol.FUNCIONARIO, self.norte)
        self.admin = self.usuario('admin', Rol.ADMINISTRADOR)
        self.coordinador = self.usuario('coord', Rol.COORDINADOR)
        self.datos = {'tipo': 'felicitacion', 'fecha': '2026-10-01', 'asunto': ' Asunto ',
                      'descripcion': ' Descripción ', 'procedencia': ' Vecindario '}

    def usuario(self, nombre, rol, delegacion=None):
        return Usuario.objects.create_user(email=nombre+'@ejemplo.cl', password='Clave!Prueba873',
            first_name='Ana', last_name='Prueba', rol=rol, delegacion=delegacion,
            cargo=self.cargo if rol == Rol.FUNCIONARIO else None)

    def foto(self):
        return (list(FelicitacionReclamo.objects.order_by('pk').values()),
                list(Actividad.objects.order_by('pk').values()),
                list(Solicitud.objects.order_by('pk').values()),
                list(CupoDiario.objects.order_by('pk').values()))

    def alta(self, actor=None, **cambios):
        self.client.force_login(actor or self.delegado)
        return self.client.post(self.nueva, {**self.datos, **cambios})

    def test_delegado_registra_ambos_tipos_y_consulta_detalle(self):
        for tipo in ('felicitacion', 'reclamo'):
            with self.subTest(tipo=tipo):
                respuesta = self.alta(tipo=tipo, asunto='Asunto '+tipo)
                self.assertEqual(respuesta.status_code, 302)
                detalle = self.client.get(respuesta['Location'])
                self.assertContains(detalle, 'Asunto '+tipo)
                self.assertContains(detalle, 'Vecindario')
                registro = FelicitacionReclamo.objects.get(tipo=tipo)
                self.assertEqual((registro.delegacion_id, registro.creado_por_id), (self.norte.pk, self.delegado.pk))
                self.assertEqual((registro.fecha, registro.descripcion, registro.procedencia),
                                 (date(2026, 10, 1), 'Descripción', 'Vecindario'))
                self.assertIsNotNone(registro.creado_en)

    def test_matriz_alcance_y_metodos(self):
        propio = self.alta(asunto='Norte privado')['Location']
        ajeno = self.alta(self.otro, asunto='Sur privado')['Location']
        antes = self.foto()
        for actor in (self.admin, self.coordinador, self.delegado, self.funcionario, self.otro):
            self.client.force_login(actor)
            respuesta = self.client.get(self.lista)
            self.assertEqual(respuesta.status_code, 200)
            global_o_norte = actor != self.otro
            global_o_sur = actor in (self.admin, self.coordinador, self.otro)
            self.assertEqual('Norte privado' in respuesta.content.decode(), global_o_norte)
            self.assertEqual('Sur privado' in respuesta.content.decode(), global_o_sur)
            self.assertEqual(self.client.get(propio).status_code, 200 if global_o_norte else 404)
            self.assertEqual(self.client.get(ajeno).status_code, 200 if global_o_sur else 404)
            self.assertEqual(self.client.post(self.lista).status_code, 405)
            self.assertEqual(self.client.post(propio).status_code, 405 if global_o_norte else 405)
            if actor in (self.admin, self.coordinador, self.funcionario):
                self.assertEqual(self.client.get(self.nueva).status_code, 403)
                self.assertEqual(self.client.post(self.nueva, self.datos).status_code, 403)
            self.assertEqual(self.foto(), antes)
        self.client.logout()
        for ruta in (self.lista, self.nueva, propio):
            self.assertEqual(self.client.get(ruta).status_code, 302)
            self.assertIn('/login/?next=', self.client.get(ruta)['Location'])
        self.assertEqual(self.foto(), antes)

    def test_campos_invalidos_forjados_y_archivos(self):
        self.client.force_login(self.delegado)
        antes = self.foto()
        casos = [({'tipo': 'inventado'}, 'Escoja una opción válida.'),
                 ({'fecha': ''}, 'Este campo es obligatorio.'),
                 ({'fecha': 'no-fecha'}, 'Introduzca una fecha válida.'),
                 ({'asunto': '   '}, 'Este campo es obligatorio.'),
                 ({'descripcion': '   '}, 'Este campo es obligatorio.'),
                 ({'procedencia': '   '}, 'Este campo es obligatorio.'),
                 ({'asunto': 'x'*151}, 'Asegúrese de que este valor tenga menos de 150 caracteres'),
                 ({'delegacion': str(self.sur.pk)}, 'Se enviaron campos no permitidos.'),
                 ({'creado_por': str(self.admin.pk)}, 'Se enviaron campos no permitidos.'),
                 ({'creado_en': '2020-01-01'}, 'Se enviaron campos no permitidos.'),
                 ({'archivo': SimpleUploadedFile('x.txt', b'privado')}, 'Se enviaron campos no permitidos.')]
        for cambio, error in casos:
            with self.subTest(cambio=cambio):
                respuesta = self.client.post(self.nueva, {**self.datos, **cambio})
                self.assertEqual(respuesta.status_code, 200)
                self.assertContains(respuesta, error)
                self.assertEqual(self.foto(), antes)

    def test_csrf_y_escape(self):
        cliente = Client(enforce_csrf_checks=True)
        cliente.force_login(self.delegado)
        antes = self.foto()
        self.assertEqual(cliente.post(self.nueva, self.datos).status_code, 403)
        self.assertEqual(self.foto(), antes)
        pagina = cliente.get(self.nueva)
        token = pagina.cookies['csrftoken'].value
        respuesta = cliente.post(self.nueva, {**self.datos, 'asunto': '<script>alert(1)</script>',
                                               'csrfmiddlewaretoken': token})
        self.assertEqual(respuesta.status_code, 302)
        detalle = cliente.get(respuesta['Location'])
        self.assertContains(detalle, '&lt;script&gt;alert(1)&lt;/script&gt;')
        self.assertNotContains(detalle, '<script>alert(1)</script>')

    def test_autoridad_persistida_y_permiso_canonico(self):
        self.client.force_login(self.delegado)
        antes = self.foto()
        grupo = Group.objects.get(name='Perfil: Delegado')
        permiso = grupo.permissions.get(codename='perfil_felicitaciones_creacion')
        grupo.permissions.remove(permiso)
        self.delegado.user_permissions.add(permiso)
        self.assertEqual(self.client.post(self.nueva, self.datos).status_code, 403)
        self.assertEqual(self.foto(), antes)
        grupo.permissions.add(permiso)
        self.norte.desactivar()
        self.assertEqual(self.client.get(self.lista).status_code, 403)
        self.assertEqual(self.client.post(self.nueva, self.datos).status_code, 403)
        self.norte.activar()
        Usuario.objects.filter(pk=self.delegado.pk).update(delegacion=self.sur)
        self.assertEqual(self.client.post(self.nueva, self.datos).status_code, 302)
        self.assertEqual(FelicitacionReclamo.objects.get().delegacion_id, self.sur.pk)
        antes = self.foto()
        Usuario.objects.filter(pk=self.delegado.pk).update(rol=Rol.FUNCIONARIO, cargo=self.cargo)
        self.assertEqual(self.client.post(self.nueva, self.datos).status_code, 403)
        self.assertEqual(self.foto(), antes)

    def test_revalidacion_dentro_de_transaccion_y_modelo(self):
        self.client.force_login(self.delegado)
        antes = self.foto()
        from organizacion.felicitaciones_reclamos import actor_vigente
        def cambiar(actor, **kwargs):
            if kwargs.get('bloqueo'):
                Usuario.objects.filter(pk=actor.pk).update(rol=Rol.FUNCIONARIO, cargo=self.cargo)
            return actor_vigente(actor, **kwargs)
        with patch('organizacion.felicitaciones_reclamos.actor_vigente', side_effect=cambiar):
            self.assertEqual(self.client.post(self.nueva, self.datos).status_code, 403)
        self.assertEqual(self.foto(), antes)
        with self.assertRaises(ValidationError):
            FelicitacionReclamo.objects.create(tipo='malo', fecha=date.today(), asunto=' ', descripcion='x',
                procedencia='x', delegacion=self.norte, creado_por=self.delegado)
        with self.assertRaises(ValidationError):
            crear(self.delegado, {**self.datos, 'delegacion': self.sur})

    def test_busqueda_paginacion_y_ausencia_de_edicion(self):
        self.client.force_login(self.delegado)
        for numero in range(26):
            FelicitacionReclamo.objects.create(tipo='reclamo', fecha=date(2026, 10, 1),
                asunto=f'Caso {numero:02}', descripcion='Detalle', procedencia='Vecindario',
                delegacion=self.norte, creado_por=self.delegado)
        antes = self.foto()
        self.assertEqual(len(self.client.get(self.lista).context['pagina']), 25)
        self.assertEqual(len(self.client.get(self.lista, {'page': 2}).context['pagina']), 1)
        respuesta = self.client.get(self.lista, {'q': 'Caso 03'})
        self.assertEqual(len(respuesta.context['pagina']), 1)
        self.assertContains(respuesta, 'Caso 03')
        pk = FelicitacionReclamo.objects.first().pk
        for accion in ('editar', 'eliminar'):
            self.assertEqual(self.client.post(self.lista + f'{pk}/{accion}/').status_code, 404)
        self.assertEqual(self.foto(), antes)

    def test_inactivo_y_actor_obsoleto_no_pueden_registrar(self):
        self.client.force_login(self.delegado)
        antes = self.foto()
        Usuario._base_manager.filter(pk=self.delegado.pk).update(is_active=False)
        self.assertEqual(self.client.post(self.nueva, self.datos).status_code, 302)
        with self.assertRaises(PermissionDenied):
            crear(self.delegado, self.datos)
        self.assertEqual(self.foto(), antes)

    def test_delegacion_y_permiso_se_releen_despues_de_serializar(self):
        from contextlib import contextmanager
        from cuentas.servicios import _identidad_serializada

        self.client.force_login(self.delegado)

        @contextmanager
        def trasladar(actor):
            with _identidad_serializada(actor) as vigente:
                Usuario.objects.filter(pk=vigente.pk).update(delegacion=self.sur)
                yield vigente

        with patch('organizacion.felicitaciones_reclamos._identidad_serializada', trasladar):
            respuesta = self.client.post(self.nueva, self.datos)
        self.assertEqual(respuesta.status_code, 302)
        registro = FelicitacionReclamo.objects.get()
        self.assertEqual((registro.delegacion_id, registro.creado_por_id),
                         (self.sur.pk, self.delegado.pk))
        self.client.force_login(self.funcionario)
        self.assertEqual(self.client.get(respuesta['Location']).status_code, 404)
        self.client.force_login(self.delegado)
        grupo = Group.objects.get(name='Perfil: Delegado')
        permiso = grupo.permissions.get(codename='perfil_felicitaciones_creacion')

        @contextmanager
        def revocar(actor):
            with _identidad_serializada(actor) as vigente:
                grupo.permissions.remove(permiso)
                yield vigente

        antes = self.foto()
        with patch('organizacion.felicitaciones_reclamos._identidad_serializada', revocar):
            self.assertEqual(self.client.post(self.nueva, self.datos).status_code, 403)
        self.assertEqual(self.foto(), antes)
        self.assertTrue(grupo.permissions.filter(pk=permiso.pk).exists())

    def test_fallo_posterior_al_insert_revierte_registro_y_cupos(self):
        self.client.force_login(self.delegado)
        guardar = FelicitacionReclamo.save

        def fallar(registro, *args, **kwargs):
            guardar(registro, *args, **kwargs)
            raise RuntimeError('Fallo posterior al registro')

        antes = self.foto()
        with patch.object(FelicitacionReclamo, 'save', fallar):
            with self.assertRaisesRegex(RuntimeError, 'Fallo posterior al registro'):
                self.client.post(self.nueva, self.datos)
        self.assertEqual(self.foto(), antes)

    def test_lectura_revocada_y_superusuario_no_crea(self):
        grupo = Group.objects.get(name='Perfil: Funcionario')
        permiso = grupo.permissions.get(codename='perfil_felicitaciones_lectura')
        grupo.permissions.remove(permiso)
        self.client.force_login(self.funcionario)
        self.assertEqual(self.client.get(self.lista).status_code, 403)
        self.admin.is_superuser = True
        self.admin.save(update_fields=['is_superuser'])
        self.admin.groups.add(Group.objects.get(name='Perfil: Delegado'))
        antes = self.foto()
        self.assertEqual(self.alta(self.admin).status_code, 403)
        self.assertEqual(self.foto(), antes)


@override_settings(PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])
class SinPuntajeTests(BaseActividades):
    def test_dos_tipos_no_cambian_tableros_ni_cupos(self):
        from indicadores.models import MetaItem
        MetaItem.objects.create(item=self.item, periodo=self.periodo, objetivo=4, peso=100)
        evidencia = self.crear_evidencia()
        evidencia.aprobar(self.delegado)
        actividad = evidencia.actividad
        actividad.revisar_puntaje(self.delegado, revision=actividad.revision_puntaje,
                                  tipo='ejecucion', beneficiario='otro', puntuar=True)

        def paneles():
            resultados = []
            for actor, ruta in ((self.funcionario, 'agenda:perfil'), (self.delegado, 'agenda:dashboard')):
                self.client.force_login(actor)
                respuesta = self.client.get(reverse(ruta))
                self.assertEqual(respuesta.status_code, 200)
                resultados.append((respuesta.context['total'], respuesta.context['conteos']))
            return resultados
        antes = paneles()
        self.assertEqual(antes[0][0], 25)
        conteos = (Actividad.objects.count(), Solicitud.objects.count(), list(CupoDiario.objects.values()))
        self.client.force_login(self.delegado)
        for tipo in ('felicitacion', 'reclamo'):
            respuesta = self.client.post('/organizacion/felicitaciones-reclamos/nueva/', {
                'tipo': tipo, 'fecha': '2026-10-01', 'asunto': 'Asunto',
                'descripcion': 'Detalle', 'procedencia': 'Vecino'})
            self.assertEqual(respuesta.status_code, 302)
        self.assertEqual(conteos, (Actividad.objects.count(), Solicitud.objects.count(), list(CupoDiario.objects.values())))
        self.assertEqual(paneles(), antes)
