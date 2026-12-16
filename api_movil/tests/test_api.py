"""Contrato de la API móvil del Funcionario."""
import json
from datetime import date, timedelta
from unittest.mock import patch

from django.urls import reverse
from django.utils import timezone

from actividades import gestion_solicitudes
from actividades.models import Actividad, CorreccionActividad, Evidencia, Solicitud
from actividades.servicios import solicitar_correccion
from actividades.tests.base import CLAVE, HOY, BaseActividades, crear_usuario, imagen_png
from api_movil.models import TokenMovil, resumir
from cuentas.validadores import Rol
from django.core.files.uploadedfile import SimpleUploadedFile


def url(nombre, *args):
    return reverse(f'api_movil:{nombre}', args=args)


class BaseApi(BaseActividades):
    def setUp(self):
        self.enterContext(patch('django.utils.timezone.localdate', return_value=HOY))

    def ingresar(self, correo='funcionario@example.com', clave=CLAVE):
        return self.client.post(url('sesion'), json.dumps({'correo': correo, 'clave': clave}),
                                content_type='application/json')

    def token(self, usuario=None):
        _, clave = TokenMovil.emitir(usuario or self.funcionario)
        return {'HTTP_AUTHORIZATION': f'Bearer {clave}'}


class Sesion(BaseApi):
    def test_ingreso_entrega_token_y_perfil(self):
        respuesta = self.ingresar('  FUNCIONARIO@example.com ')
        self.assertEqual(respuesta.status_code, 201)
        datos = respuesta.json()
        self.assertEqual(datos['funcionario']['correo'], 'funcionario@example.com')
        self.assertEqual(datos['funcionario']['delegacion'], self.delegacion.nombre)
        self.assertEqual(datos['funcionario']['cargo'], self.cargo.nombre)
        # La base guarda solo el resumen del token.
        token = TokenMovil.objects.get()
        self.assertEqual(token.clave_hash, resumir(datos['token']))
        self.assertNotEqual(token.clave_hash, datos['token'])

    def test_credenciales_invalidas(self):
        respuesta = self.ingresar(clave='otra')
        self.assertEqual(respuesta.status_code, 401)
        self.assertEqual(respuesta.json()['codigo'], 'credenciales')
        self.assertFalse(TokenMovil.objects.exists())

    def test_solo_funcionarios(self):
        for correo in ('delegado@example.com', 'coordinador@example.com', 'admin@example.com'):
            respuesta = self.ingresar(correo)
            self.assertEqual(respuesta.status_code, 403, correo)
            self.assertEqual(respuesta.json()['codigo'], 'rol_no_permitido')
        self.assertFalse(TokenMovil.objects.exists())

    def test_contrasena_temporal_se_cambia_en_la_web(self):
        self.funcionario.contrasena_temporal = True
        self.funcionario.save(update_fields=['contrasena_temporal'])
        respuesta = self.ingresar()
        self.assertEqual(respuesta.status_code, 403)
        self.assertEqual(respuesta.json()['codigo'], 'contrasena_temporal')

    def test_cuerpo_invalido(self):
        respuesta = self.client.post(url('sesion'), 'no-json', content_type='application/json')
        self.assertEqual(respuesta.status_code, 400)

    def test_cerrar_sesion_revoca_el_token(self):
        cabecera = self.token()
        self.assertEqual(self.client.delete(url('sesion'), **cabecera).status_code, 204)
        self.assertFalse(TokenMovil.objects.exists())
        self.assertEqual(self.client.get(url('perfil'), **cabecera).status_code, 401)


class Token(BaseApi):
    def test_sin_token_o_token_falso(self):
        self.assertEqual(self.client.get(url('perfil')).status_code, 401)
        respuesta = self.client.get(url('perfil'), HTTP_AUTHORIZATION='Bearer inventado')
        self.assertEqual(respuesta.status_code, 401)
        self.assertEqual(respuesta.json()['codigo'], 'sesion_invalida')

    def test_la_cookie_de_sesion_web_no_basta(self):
        self.client.force_login(self.funcionario)
        self.assertEqual(self.client.get(url('perfil')).status_code, 401)

    def test_token_expirado(self):
        cabecera = self.token()
        TokenMovil.objects.update(expira_en=timezone.now() - timedelta(minutes=1))
        self.assertEqual(self.client.get(url('perfil'), **cabecera).status_code, 401)

    def test_desactivar_la_cuenta_invalida_el_token(self):
        cabecera = self.token()
        self.funcionario.is_active = False
        self.funcionario.save()
        self.assertEqual(self.client.get(url('perfil'), **cabecera).status_code, 401)
        self.assertFalse(TokenMovil.objects.exists())

    def test_perfil(self):
        respuesta = self.client.get(url('perfil'), **self.token())
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta.json()['rol'], Rol.FUNCIONARIO)


class Actividades(BaseApi):
    def test_lista_solo_las_propias_con_su_estado(self):
        sin_evidencia = self.crear_actividad(descripcion='Sin foto (demo)')
        pendiente = self.crear_evidencia(self.crear_actividad(descripcion='Pendiente (demo)'))
        rechazada = self.crear_evidencia(self.crear_actividad(descripcion='Rechazada (demo)'))
        rechazada.rechazar(self.delegado, 'Foto borrosa')
        companero = crear_usuario('otro@example.com', Rol.FUNCIONARIO, self.delegacion, self.cargo)
        self.crear_actividad(funcionario=companero, descripcion='Ajena (demo)')

        respuesta = self.client.get(url('actividades'), **self.token())
        self.assertEqual(respuesta.status_code, 200)
        por_id = {a['id']: a for a in respuesta.json()['actividades']}
        self.assertEqual(len(por_id), 3)
        self.assertEqual(por_id[str(sin_evidencia.pk)]['estado'], 'sin_evidencia')
        self.assertTrue(por_id[str(sin_evidencia.pk)]['puedeSubirEvidencia'])
        self.assertEqual(por_id[str(pendiente.actividad.pk)]['estado'], 'revision')
        fila = por_id[str(rechazada.actividad.pk)]
        self.assertEqual(fila['estado'], 'rechazada')
        self.assertEqual(fila['observacion'], 'Foto borrosa')
        self.assertFalse(fila['puedeSubirEvidencia'])

    def test_subir_evidencia_a_actividad_existente(self):
        actividad = self.crear_actividad()
        cabecera = self.token()
        respuesta = self.client.post(url('evidencia', actividad.pk), {'foto': imagen_png()}, **cabecera)
        self.assertEqual(respuesta.status_code, 201, respuesta.content)
        self.assertEqual(respuesta.json()['estado'], 'revision')
        self.assertEqual(Evidencia.objects.get().estado, Evidencia.Estado.PENDIENTE)
        # Una segunda entrega ya no corresponde.
        otra = self.client.post(url('evidencia', actividad.pk), {'foto': imagen_png()}, **cabecera)
        self.assertEqual(otra.status_code, 404)

    def test_evidencia_de_otro_funcionario_no_existe(self):
        companero = crear_usuario('otro@example.com', Rol.FUNCIONARIO, self.delegacion, self.cargo)
        ajena = self.crear_actividad(funcionario=companero)
        respuesta = self.client.post(url('evidencia', ajena.pk), {'foto': imagen_png()}, **self.token())
        self.assertEqual(respuesta.status_code, 404)
        self.assertFalse(Evidencia.objects.exists())

    def test_evidencia_rechaza_formato_no_permitido(self):
        actividad = self.crear_actividad()
        pdf = SimpleUploadedFile('acta.pdf', b'%PDF-1.4', content_type='application/pdf')
        respuesta = self.client.post(url('evidencia', actividad.pk), {'foto': pdf}, **self.token())
        self.assertEqual(respuesta.status_code, 400)
        self.assertIn('foto', respuesta.json()['campos'])

    def test_la_app_no_puede_crear_actividades(self):
        datos = {'fecha': HOY.isoformat(), 'item': self.item.pk,
                 'descripcion': 'Visita a sede vecinal (demo)', 'accion': 'Levantamiento',
                 'foto': imagen_png()}
        respuesta = self.client.post(url('actividades'), datos, **self.token())
        self.assertEqual(respuesta.status_code, 405)
        self.assertFalse(Actividad.objects.exists())

    def test_items_y_cabecera_de_su_delegacion(self):
        cabecera = self.token()
        items = self.client.get(url('items'), **cabecera).json()['items']
        self.assertEqual([i['nombre'] for i in items], [self.item.nombre])
        directivos = self.client.get(url('cabecera'), **cabecera).json()['directivos']
        self.assertEqual([d['correo'] for d in directivos], ['delegado@example.com'])


class DetalleYRechazos(BaseApi):
    def fila(self, actividad, cabecera=None):
        datos = self.client.get(url('actividades'), **(cabecera or self.token())).json()['actividades']
        return next(a for a in datos if a['id'] == str(actividad.pk))

    def test_ficha_completa_de_cualquier_estado(self):
        aprobada = self.crear_evidencia(self.crear_actividad(descripcion='Aprobada (demo)'))
        aprobada.aprobar(self.delegado)
        fila = self.fila(aprobada.actividad)
        self.assertEqual(fila['estado'], 'aprobada')
        self.assertEqual(fila['estadoTexto'], 'Aprobada')
        self.assertEqual(fila['accion'], 'Derivación a DIDECO')
        self.assertEqual(fila['contacto'], 'Vecino Demo')
        self.assertTrue(fila['tieneFoto'])
        self.assertEqual(fila['tipoRechazo'], '')
        self.assertEqual([h['texto'] for h in fila['historial']],
                         ['Evidencia aprobada por el delegado/a', 'Foto enviada al SGR'])

    def test_foto_rechazada_muestra_motivo_y_admite_otra_foto(self):
        evidencia = self.crear_evidencia()
        evidencia.rechazar(self.delegado, 'La foto está borrosa')
        cabecera = self.token()
        fila = self.fila(evidencia.actividad, cabecera)
        self.assertEqual(fila['estado'], 'rechazada')
        self.assertEqual(fila['motivo'], 'La foto está borrosa')
        self.assertEqual(fila['tipoRechazo'], 'foto')
        self.assertTrue(fila['puedeReenviarFoto'])
        self.assertIn('Evidencia rechazada: La foto está borrosa', [h['texto'] for h in fila['historial']])

        respuesta = self.client.post(url('evidencia', evidencia.actividad.pk),
                                     {'foto': imagen_png('nueva.png')}, **cabecera)
        self.assertEqual(respuesta.status_code, 201, respuesta.content)
        self.assertEqual(respuesta.json()['estado'], 'revision')
        evidencia.refresh_from_db()
        self.assertEqual(evidencia.estado, Evidencia.Estado.PENDIENTE)
        self.assertEqual(evidencia.observacion, '')
        # En revisión ya no admite otra foto.
        otra = self.client.post(url('evidencia', evidencia.actividad.pk), {'foto': imagen_png()}, **cabecera)
        self.assertEqual(otra.status_code, 404)

    def test_correccion_de_datos_muestra_motivo_y_no_admite_foto(self):
        evidencia = self.crear_evidencia()
        evidencia.aprobar(self.delegado)
        actividad = evidencia.actividad
        solicitar_correccion(self.delegado, actividad.pk, revision=actividad.revision_puntaje,
                             motivo='El contacto no corresponde')
        cabecera = self.token()
        fila = self.fila(actividad, cabecera)
        self.assertEqual(fila['estado'], 'rechazada')
        self.assertEqual(fila['estadoTexto'], 'Corrección solicitada')
        self.assertEqual(fila['motivo'], 'El contacto no corresponde')
        self.assertEqual(fila['tipoRechazo'], 'datos')
        self.assertFalse(fila['puedeReenviarFoto'])
        respuesta = self.client.post(url('evidencia', actividad.pk), {'foto': imagen_png()}, **cabecera)
        self.assertEqual(respuesta.status_code, 404)
        self.assertEqual(CorreccionActividad.objects.get().estado, 'solicitada')

    def test_ver_la_foto_solo_el_dueno(self):
        evidencia = self.crear_evidencia()
        respuesta = self.client.get(url('evidencia', evidencia.actividad.pk), **self.token())
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta['Cache-Control'], 'private, no-store')
        self.assertTrue(b''.join(respuesta.streaming_content).startswith(b'\x89PNG'))
        companero = crear_usuario('otro@example.com', Rol.FUNCIONARIO, self.delegacion, self.cargo)
        ajena = self.client.get(url('evidencia', evidencia.actividad.pk), **self.token(companero))
        self.assertEqual(ajena.status_code, 404)
        sin_foto = self.client.get(url('evidencia', self.crear_actividad().pk), **self.token())
        self.assertEqual(sin_foto.status_code, 404)

    def test_reenvio_bloqueado_por_ausencia(self):
        from cuentas.models import Ausencia
        evidencia = self.crear_evidencia()
        evidencia.rechazar(self.delegado, 'Borrosa')
        # ausencia_activa usa la fecha real del sistema.
        Ausencia.objects.create(funcionario=self.funcionario, fecha_inicio=date.today(), dias=3,
                                motivo=Ausencia.Motivo.choices[0][0], registrado_por=self.delegado)
        respuesta = self.client.post(url('evidencia', evidencia.actividad.pk), {'foto': imagen_png()}, **self.token())
        self.assertEqual(respuesta.status_code, 403)
        self.assertEqual(respuesta.json()['codigo'], 'ausencia')


class Compromisos(BaseApi):
    def compromiso(self, funcionario=None, **cambios):
        datos = dict(funcionario=funcionario or self.funcionario, creador=self.delegado, item=self.item,
                     descripcion='Reparar luminaria (demo)', contacto='Junta Demo',
                     telefono='+56912345678', fecha_limite=HOY + timedelta(days=10))
        datos.update(cambios)
        solicitud = Solicitud(**datos)
        solicitud.full_clean()
        solicitud.save()
        return solicitud

    def listar(self, cabecera=None):
        respuesta = self.client.get(url('compromisos'), **(cabecera or self.token()))
        self.assertEqual(respuesta.status_code, 200)
        return {c['id']: c for c in respuesta.json()['compromisos']}

    def test_lista_solo_los_propios(self):
        propio = self.compromiso()
        companero = crear_usuario('otro@example.com', Rol.FUNCIONARIO, self.delegacion, self.cargo)
        self.compromiso(funcionario=companero)
        filas = self.listar()
        self.assertEqual(list(filas), [str(propio.pk)])
        fila = filas[str(propio.pk)]
        self.assertEqual(fila['codigo'], propio.codigo)
        self.assertEqual(fila['estado'], 'ingresado')
        self.assertEqual(fila['semaforo'], 'sin_evidencia')
        self.assertEqual(fila['plazo'], 'en_plazo')
        self.assertTrue(fila['puedeSubirFoto'])
        self.assertEqual(fila['contacto'], 'Junta Demo')

    def test_foto_rechazo_motivo_y_reenvio(self):
        solicitud = self.compromiso()
        cabecera = self.token()
        enviar = self.client.post(url('foto_compromiso', solicitud.pk),
                                  {'revision': solicitud.revision, 'foto': imagen_png()}, **cabecera)
        self.assertEqual(enviar.status_code, 201, enviar.content)
        self.assertEqual(enviar.json()['semaforo'], 'revision')
        self.assertFalse(enviar.json()['puedeSubirFoto'])
        foto = self.client.get(url('foto_compromiso', solicitud.pk), **cabecera)
        self.assertEqual(foto.status_code, 200)

        solicitud.refresh_from_db()
        gestion_solicitudes.revisar(self.delegado, solicitud.pk, solicitud.revision, 'rechazar',
                                    'No se ve la luminaria reparada')
        fila = self.listar(cabecera)[str(solicitud.pk)]
        self.assertEqual(fila['semaforo'], 'rechazada')
        self.assertEqual(fila['motivo'], 'No se ve la luminaria reparada')
        self.assertTrue(fila['puedeSubirFoto'])

        otra = self.client.post(url('foto_compromiso', solicitud.pk),
                                {'revision': fila['revision'], 'foto': imagen_png('otra.png')}, **cabecera)
        self.assertEqual(otra.status_code, 201, otra.content)
        self.assertEqual(otra.json()['motivo'], '')
        self.assertEqual(Solicitud.objects.get().estado, Solicitud.Estado.POR_VERIFICAR)

    def test_revision_vieja_da_conflicto(self):
        solicitud = self.compromiso()
        respuesta = self.client.post(url('foto_compromiso', solicitud.pk),
                                     {'revision': solicitud.revision + 5, 'foto': imagen_png()}, **self.token())
        self.assertEqual(respuesta.status_code, 409)
        self.assertEqual(respuesta.json()['codigo'], 'conflicto')
        self.assertFalse(Solicitud.objects.get().foto)

    def test_compromiso_ajeno_no_existe(self):
        companero = crear_usuario('otro@example.com', Rol.FUNCIONARIO, self.delegacion, self.cargo)
        ajeno = self.compromiso(funcionario=companero)
        cabecera = self.token()
        self.assertEqual(self.client.get(url('foto_compromiso', ajeno.pk), **cabecera).status_code, 404)
        respuesta = self.client.post(url('foto_compromiso', ajeno.pk),
                                     {'revision': ajeno.revision, 'foto': imagen_png()}, **cabecera)
        self.assertEqual(respuesta.status_code, 404)
        self.assertFalse(Solicitud.objects.get().foto)


class Cors(BaseApi):
    def test_preflight_de_la_app(self):
        respuesta = self.client.options(url('actividades'), HTTP_ORIGIN='https://localhost')
        self.assertEqual(respuesta.status_code, 204)
        self.assertEqual(respuesta['Access-Control-Allow-Origin'], 'https://localhost')
        self.assertIn('Authorization', respuesta['Access-Control-Allow-Headers'])

    def test_origen_ajeno_no_recibe_cors(self):
        respuesta = self.client.options(url('actividades'), HTTP_ORIGIN='https://sitio-ajeno.example')
        self.assertNotIn('Access-Control-Allow-Origin', respuesta)

    def test_metodo_no_permitido(self):
        respuesta = self.client.put(url('perfil'), **self.token())
        self.assertEqual(respuesta.status_code, 405)
