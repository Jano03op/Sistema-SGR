"""Pruebas de la API REST: token, permisos por rol, datos sensibles y la transacción completa."""
import shutil
import tempfile
from datetime import timedelta

from django.core.cache import cache
from django.test import override_settings
from rest_framework.test import APITestCase

from actividades.calendario import hoy_local
from actividades.models import Actividad
from actividades.tests.base import CLAVE, crear_usuario, imagen_png
from cuentas.models import Usuario
from cuentas.validadores import Rol
from indicadores.models import Item, MetaItem, Periodo
from organizacion.models import Cargo, Delegacion, FelicitacionReclamo, Persona


class BaseAPI(APITestCase):
    """Escenario: dos delegaciones, un usuario de cada rol y un período abierto que incluye hoy."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        carpeta = tempfile.mkdtemp()
        cls.addClassCleanup(shutil.rmtree, carpeta, ignore_errors=True)
        cls.enterClassContext(override_settings(MEDIA_ROOT=carpeta))

    @classmethod
    def setUpTestData(cls):
        cls.hoy = hoy_local()
        cls.delegacion = Delegacion.objects.create(nombre='Centro (demo)')
        cls.otra_delegacion = Delegacion.objects.create(nombre='Rural (demo)')
        cls.cargo = Cargo.objects.create(nombre='Gestor territorial (demo)')
        cls.otro_cargo = Cargo.objects.create(nombre='Administrativo (demo)')
        cls.periodo = Periodo.objects.create(
            nombre='Período demo', fecha_inicio=cls.hoy - timedelta(days=60),
            fecha_fin=cls.hoy + timedelta(days=60), abierto=True)
        cls.item = Item.objects.create(nombre='Visitas', cargo=cls.cargo, delegacion=cls.delegacion)
        cls.item_otro_cargo = Item.objects.create(nombre='Informes', cargo=cls.otro_cargo, delegacion=cls.delegacion)
        cls.item_ajeno = Item.objects.create(nombre='Visitas B', cargo=cls.cargo, delegacion=cls.otra_delegacion)

        cls.admin = crear_usuario('admin@example.com', Rol.ADMINISTRADOR)
        cls.coordinador = crear_usuario('coordinador@example.com', Rol.COORDINADOR)
        cls.delegado = crear_usuario('delegado@example.com', Rol.DELEGADO, cls.delegacion)
        cls.delegado_ajeno = crear_usuario('delegado.b@example.com', Rol.DELEGADO, cls.otra_delegacion)
        cls.funcionario = crear_usuario('funcionario@example.com', Rol.FUNCIONARIO, cls.delegacion, cls.cargo)

    def setUp(self):
        cache.clear()  # el límite de peticiones guarda contadores en caché

    def entrar(self, usuario):
        """Pide el token como lo haría cualquier cliente y lo deja puesto en las cabeceras."""
        respuesta = self.client.post('/api/token/', {'email': usuario.email, 'password': CLAVE}, format='json')
        self.assertEqual(respuesta.status_code, 200, respuesta.content)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {respuesta.json()['access']}")
        return respuesta.json()

    def datos_actividad(self, **cambios):
        datos = {'item': self.item.pk, 'fecha': self.hoy.isoformat(), 'descripcion': 'Atención a un vecino (ficticio)',
                 'accion': 'Derivación', 'contacto': 'Vecino Demo', 'telefono': '+56912345678',
                 'tipo_declarado': 'ejecucion', 'beneficiario_declarado': 'otro'}
        datos.update(cambios)
        return datos


class TokenTests(BaseAPI):

    def test_token_con_clave_correcta_entrega_access_y_refresh(self):
        tokens = self.entrar(self.admin)
        self.assertIn('access', tokens)
        self.assertIn('refresh', tokens)

    def test_clave_incorrecta_responde_401_en_json(self):
        r = self.client.post('/api/token/', {'email': self.admin.email, 'password': 'mala'}, format='json')
        self.assertEqual(r.status_code, 401)
        self.assertEqual(r.json()['codigo'], 401)

    def test_sin_token_responde_401(self):
        r = self.client.get('/api/delegaciones/')
        self.assertEqual(r.status_code, 401)
        self.assertIn('error', r.json())

    def test_refresh_entrega_access_nuevo_y_el_refresh_usado_queda_invalido(self):
        tokens = self.entrar(self.admin)
        r = self.client.post('/api/refresca/', {'refresh': tokens['refresh']}, format='json')
        self.assertEqual(r.status_code, 200)
        self.assertIn('access', r.json())
        repetido = self.client.post('/api/refresca/', {'refresh': tokens['refresh']}, format='json')
        self.assertEqual(repetido.status_code, 401)

    def test_cuenta_desactivada_no_puede_usar_su_token(self):
        self.entrar(self.funcionario)
        self.funcionario.is_active = False
        self.funcionario.save(update_fields=['is_active'])
        self.assertEqual(self.client.get('/api/yo/').status_code, 401)

    def test_cambiar_clave_invalida_los_tokens_anteriores(self):
        self.entrar(self.funcionario)
        self.funcionario.set_password('Otra-clave-segura-2026!')
        self.funcionario.save(update_fields=['password'])
        self.assertEqual(self.client.get('/api/yo/').status_code, 401)

    def test_limite_de_intentos_en_el_token(self):
        for _ in range(10):
            self.client.post('/api/token/', {'email': self.admin.email, 'password': 'mala'}, format='json')
        r = self.client.post('/api/token/', {'email': self.admin.email, 'password': 'mala'}, format='json')
        self.assertEqual(r.status_code, 429)

    def test_swagger_y_esquema_abren_sin_token(self):
        self.assertEqual(self.client.get('/api/docs/').status_code, 200)
        self.assertEqual(self.client.get('/api/esquema/').status_code, 200)

    def test_yo_devuelve_la_cuenta_del_token_sin_contrasena(self):
        self.entrar(self.delegado)
        datos = self.client.get('/api/yo/').json()
        self.assertEqual(datos['rol'], Rol.DELEGADO)
        self.assertNotIn('password', datos)


class DelegacionTests(BaseAPI):

    def test_admin_hace_el_crud_y_delete_desactiva(self):
        self.entrar(self.admin)
        r = self.client.post('/api/delegaciones/', {'nombre': 'Nueva (demo)'}, format='json')
        self.assertEqual(r.status_code, 201)
        pk = r.json()['id']
        self.assertEqual(self.client.put(f'/api/delegaciones/{pk}/', {'nombre': 'Editada', 'activa': True},
                                         format='json').status_code, 200)
        self.assertEqual(self.client.delete(f'/api/delegaciones/{pk}/').status_code, 204)
        self.assertFalse(Delegacion.objects.get(pk=pk).activa)  # sigue existiendo, solo inactiva

    def test_funcionario_solo_ve_su_delegacion_y_no_escribe(self):
        self.entrar(self.funcionario)
        nombres = [d['nombre'] for d in self.client.get('/api/delegaciones/').json()['results']]
        self.assertEqual(nombres, [self.delegacion.nombre])
        self.assertEqual(self.client.get(f'/api/delegaciones/{self.otra_delegacion.pk}/').status_code, 404)
        r = self.client.post('/api/delegaciones/', {'nombre': 'X'}, format='json')
        self.assertEqual(r.status_code, 403)
        self.assertEqual(r.json()['codigo'], 403)

    def test_nombre_vacio_responde_400_con_detalle(self):
        self.entrar(self.admin)
        r = self.client.post('/api/delegaciones/', {}, format='json')
        self.assertEqual(r.status_code, 400)
        self.assertIn('nombre', r.json()['detalle'])


class ItemYMetaTests(BaseAPI):

    def test_delegado_crea_items_solo_en_su_delegacion(self):
        self.entrar(self.delegado)
        r = self.client.post('/api/items/', {'nombre': 'Talleres', 'cargo': self.cargo.pk,
                                             'delegacion': self.otra_delegacion.pk}, format='json')
        self.assertEqual(r.status_code, 201)
        self.assertEqual(r.json()['delegacion'], self.delegacion.pk)

    def test_delegado_no_ve_items_de_otra_delegacion(self):
        self.entrar(self.delegado)
        self.assertEqual(self.client.get(f'/api/items/{self.item_ajeno.pk}/').status_code, 404)

    def test_funcionario_ve_solo_items_de_su_cargo_y_no_escribe(self):
        self.entrar(self.funcionario)
        ids = [i['id'] for i in self.client.get('/api/items/').json()['results']]
        self.assertEqual(ids, [self.item.pk])
        self.assertEqual(self.client.post('/api/items/', {'nombre': 'X', 'cargo': self.cargo.pk,
                                                          'delegacion': self.delegacion.pk}, format='json').status_code, 403)

    def test_delete_de_item_lo_desactiva(self):
        self.entrar(self.admin)
        self.assertEqual(self.client.delete(f'/api/items/{self.item_otro_cargo.pk}/').status_code, 204)
        self.assertFalse(Item.objects.get(pk=self.item_otro_cargo.pk).activo)

    def test_meta_respeta_las_reglas_del_modelo(self):
        self.entrar(self.delegado)
        ok = self.client.post('/api/metas/', {'item': self.item.pk, 'periodo': self.periodo.pk,
                                              'objetivo': 5, 'peso': 80}, format='json')
        self.assertEqual(ok.status_code, 201)
        repetida = self.client.post('/api/metas/', {'item': self.item.pk, 'periodo': self.periodo.pk,
                                                    'objetivo': 5, 'peso': 10}, format='json')
        self.assertEqual(repetida.status_code, 400)

    def test_delegado_no_pone_metas_a_items_ajenos(self):
        self.entrar(self.delegado)
        r = self.client.post('/api/metas/', {'item': self.item_ajeno.pk, 'periodo': self.periodo.pk,
                                             'objetivo': 1, 'peso': 10}, format='json')
        self.assertEqual(r.status_code, 400)
        self.assertIn('item', r.json()['detalle'])

    def test_periodos_que_se_solapan_se_rechazan_y_solo_admin_escribe(self):
        self.entrar(self.admin)
        r = self.client.post('/api/periodos/', {'nombre': 'Choca', 'fecha_inicio': self.hoy.isoformat(),
                                                'fecha_fin': self.hoy.isoformat(), 'abierto': False}, format='json')
        self.assertEqual(r.status_code, 400)
        self.entrar(self.delegado)
        self.assertEqual(self.client.post('/api/periodos/', {}, format='json').status_code, 403)

    def test_periodo_con_metas_no_se_borra(self):
        MetaItem.objects.create(item=self.item, periodo=self.periodo, objetivo=1, peso=10)
        self.entrar(self.admin)
        self.assertEqual(self.client.delete(f'/api/periodos/{self.periodo.pk}/').status_code, 409)


class UsuarioYPersonaTests(BaseAPI):

    def test_admin_ve_el_correo_y_nunca_la_contrasena(self):
        self.entrar(self.admin)
        datos = self.client.get(f'/api/usuarios/{self.funcionario.pk}/').json()
        self.assertEqual(datos['email'], self.funcionario.email)
        self.assertNotIn('password', datos)

    def test_delegado_ve_sus_funcionarios_sin_correo(self):
        self.entrar(self.delegado)
        resultados = self.client.get('/api/usuarios/').json()['results']
        self.assertEqual([u['id'] for u in resultados], [self.funcionario.pk])
        self.assertNotIn('email', resultados[0])
        self.assertEqual(self.client.post('/api/usuarios/', {}, format='json').status_code, 403)

    def test_admin_crea_usuario_con_reglas_de_contrasena(self):
        self.entrar(self.admin)
        datos = {'email': 'nuevo@example.com', 'first_name': 'Nuevo', 'last_name': 'Demo',
                 'rol': Rol.FUNCIONARIO, 'delegacion': self.delegacion.pk, 'cargo': self.cargo.pk}
        debil = self.client.post('/api/usuarios/', {**datos, 'password': '123'}, format='json')
        self.assertEqual(debil.status_code, 400)
        r = self.client.post('/api/usuarios/', {**datos, 'password': 'Clave-segura-2026!'}, format='json')
        self.assertEqual(r.status_code, 201)
        self.assertTrue(Usuario.objects.get(email='nuevo@example.com').check_password('Clave-segura-2026!'))

    def test_delete_desactiva_la_cuenta_pero_no_la_propia(self):
        self.entrar(self.admin)
        self.assertEqual(self.client.delete(f'/api/usuarios/{self.admin.pk}/').status_code, 409)
        self.assertEqual(self.client.delete(f'/api/usuarios/{self.funcionario.pk}/').status_code, 204)
        self.assertFalse(Usuario.objects.get(pk=self.funcionario.pk).is_active)

    def test_rut_telefono_y_correo_de_personas_solo_para_admin(self):
        persona = Persona(rut='11111111-1', nombre='Vecina Demo', telefono='+56911111111', email='v@example.com')
        persona.save()
        self.entrar(self.admin)
        completo = self.client.get(f'/api/personas/{persona.pk}/').json()
        self.assertEqual(completo['rut'], persona.rut)
        self.entrar(self.funcionario)
        publico = self.client.get(f'/api/personas/{persona.pk}/').json()
        self.assertEqual(set(publico), {'id', 'nombre'})
        self.assertEqual(self.client.post('/api/personas/', {'nombre': 'X'}, format='json').status_code, 403)


class FelicitacionReclamoTests(BaseAPI):

    def test_delegado_registra_y_funcionario_no_ve_la_procedencia(self):
        self.entrar(self.delegado)
        r = self.client.post('/api/felicitaciones-reclamos/', {
            'tipo': 'reclamo', 'fecha': self.hoy.isoformat(), 'asunto': 'Demora',
            'descripcion': 'Texto ficticio', 'procedencia': 'Vecina Demo'}, format='json')
        self.assertEqual(r.status_code, 201, r.content)
        self.assertEqual(r.json()['delegacion'], self.delegacion.pk)
        pk = r.json()['id']
        self.entrar(self.funcionario)
        visto = self.client.get(f'/api/felicitaciones-reclamos/{pk}/').json()
        self.assertNotIn('procedencia', visto)
        self.assertEqual(self.client.post('/api/felicitaciones-reclamos/', {}, format='json').status_code, 403)

    def test_no_se_editan_ni_se_borran(self):
        registro = FelicitacionReclamo.objects.create(
            tipo='felicitacion', fecha=self.hoy, asunto='Gracias', descripcion='Ficticio',
            procedencia='Demo', delegacion=self.delegacion, creado_por=self.delegado)
        self.entrar(self.delegado)
        self.assertEqual(self.client.delete(f'/api/felicitaciones-reclamos/{registro.pk}/').status_code, 405)


class ActividadTests(BaseAPI):
    """La transacción completa: registrar, subir evidencia y validar."""

    def test_flujo_completo_registro_evidencia_y_validacion(self):
        # 1. El funcionario registra; el dueño sale del token aunque mande otro.
        self.entrar(self.funcionario)
        r = self.client.post('/api/actividades/', self.datos_actividad(funcionario=self.delegado.pk), format='json')
        self.assertEqual(r.status_code, 201, r.content)
        actividad = r.json()
        self.assertEqual(actividad['funcionario'], self.funcionario.pk)
        self.assertTrue(actividad['codigo'].startswith('ACT-'))
        self.assertEqual(actividad['telefono'], '+56912345678')  # el dueño ve su dato
        pk = actividad['id']

        # 2. Sube la foto de evidencia.
        r = self.client.post(f'/api/actividades/{pk}/evidencia/', {'archivo': imagen_png()}, format='multipart')
        self.assertEqual(r.status_code, 201, r.content)
        self.assertEqual(r.json()['estado_evidencia'], 'pendiente')

        # El funcionario no puede validarse a sí mismo.
        r = self.client.post(f'/api/actividades/{pk}/validar/', {'accion': 'aprobar'}, format='json')
        self.assertEqual(r.status_code, 403)

        # 3. El delegado de su delegación aprueba, sin ver el teléfono del vecino.
        self.entrar(self.delegado)
        r = self.client.post(f'/api/actividades/{pk}/validar/', {'accion': 'aprobar'}, format='json')
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.json()['estado_evidencia'], 'aprobada')
        self.assertNotIn('telefono', r.json())
        self.assertTrue(r.json()['tiene_contacto'])

        # Con la evidencia aprobada ya no se edita, y las actividades no se borran.
        self.entrar(self.funcionario)
        r = self.client.patch(f'/api/actividades/{pk}/', {'descripcion': 'Otra'}, format='json')
        self.assertEqual(r.status_code, 409)
        self.assertEqual(self.client.delete(f'/api/actividades/{pk}/').status_code, 409)

    def test_rechazo_exige_motivo(self):
        actividad = self.crear_con_evidencia()
        self.entrar(self.delegado)
        r = self.client.post(f'/api/actividades/{actividad.pk}/validar/', {'accion': 'rechazar'}, format='json')
        self.assertEqual(r.status_code, 400)
        r = self.client.post(f'/api/actividades/{actividad.pk}/validar/',
                             {'accion': 'rechazar', 'observacion': 'Foto borrosa'}, format='json')
        self.assertEqual(r.json()['estado_evidencia'], 'rechazada')

    def test_funcionario_edita_mientras_no_tenga_evidencia(self):
        self.entrar(self.funcionario)
        pk = self.client.post('/api/actividades/', self.datos_actividad(), format='json').json()['id']
        r = self.client.patch(f'/api/actividades/{pk}/', {'descripcion': 'Corregida'}, format='json')
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(Actividad.objects.get(pk=pk).descripcion, 'Corregida')

    def test_reglas_de_negocio_al_registrar(self):
        self.entrar(self.funcionario)
        otro_cargo = self.client.post('/api/actividades/', self.datos_actividad(item=self.item_otro_cargo.pk),
                                      format='json')
        self.assertEqual(otro_cargo.status_code, 400)
        futura = self.client.post('/api/actividades/', self.datos_actividad(
            fecha=(self.hoy + timedelta(days=3)).isoformat()), format='json')
        self.assertEqual(futura.status_code, 400)

    def test_limite_de_siete_registros_por_dia(self):
        self.entrar(self.funcionario)
        for _ in range(7):
            self.assertEqual(self.client.post('/api/actividades/', self.datos_actividad(), format='json').status_code, 201)
        r = self.client.post('/api/actividades/', self.datos_actividad(), format='json')
        self.assertEqual(r.status_code, 400)
        self.assertIn('7 registros', str(r.json()['detalle']))

    def test_alcance_y_datos_sensibles_por_rol(self):
        actividad = self.crear_con_evidencia()
        self.entrar(self.delegado_ajeno)
        self.assertEqual(self.client.get(f'/api/actividades/{actividad.pk}/').status_code, 404)
        self.entrar(self.coordinador)
        visto = self.client.get(f'/api/actividades/{actividad.pk}/').json()
        self.assertNotIn('contacto', visto)
        self.assertEqual(self.client.post('/api/actividades/', self.datos_actividad(), format='json').status_code, 403)
        self.entrar(self.admin)
        self.assertEqual(self.client.get(f'/api/actividades/{actividad.pk}/').json()['telefono'], '+56912345678')

    def test_delegado_asigna_a_un_funcionario_de_su_delegacion(self):
        self.entrar(self.delegado)
        sin_funcionario = self.client.post('/api/actividades/', self.datos_actividad(), format='json')
        self.assertEqual(sin_funcionario.status_code, 400)
        r = self.client.post('/api/actividades/', self.datos_actividad(funcionario=self.funcionario.pk), format='json')
        self.assertEqual(r.status_code, 201, r.content)
        self.assertEqual(r.json()['asignada_por'], self.delegado.pk)

    def crear_con_evidencia(self):
        self.entrar(self.funcionario)
        pk = self.client.post('/api/actividades/', self.datos_actividad(), format='json').json()['id']
        self.client.post(f'/api/actividades/{pk}/evidencia/', {'archivo': imagen_png()}, format='multipart')
        self.client.credentials()
        return Actividad.objects.get(pk=pk)


class ErroresTests(BaseAPI):

    def test_recurso_inexistente_responde_404_en_json(self):
        self.entrar(self.admin)
        r = self.client.get('/api/delegaciones/999999/')
        self.assertEqual(r.status_code, 404)
        self.assertEqual(r.json(), {'error': 'El recurso solicitado no existe.', 'codigo': 404})
