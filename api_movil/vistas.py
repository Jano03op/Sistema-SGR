"""Endpoints JSON de la app móvil del Funcionario.

Cada operación reutiliza los formularios y servicios de la web del SGR, de modo
que la app aplica exactamente las mismas reglas (plazos, cupos, períodos,
ausencias, formatos de imagen y propiedad de las actividades).
"""
import json

from django.core.exceptions import PermissionDenied, ValidationError
from django.db import IntegrityError, OperationalError
from django.db.models import Prefetch
from django.http import FileResponse, Http404, HttpResponse, JsonResponse

from actividades import gestion_solicitudes
from actividades.alertas import cargar_configuracion, clasificar
from actividades.formularios import FormularioCorregir, FormularioEntrega
from actividades.formularios_solicitudes import FormularioFoto
from actividades.models import (Actividad, CorreccionActividad, Evidencia, MovimientoSolicitud,
                                Solicitud, Validacion)
from actividades.servicios import entregar_evidencia
from cuentas.formularios import FormularioDeAcceso
from cuentas.models import Usuario, ausencia_activa
from cuentas.validadores import Rol
from indicadores.models import Item

from .models import TokenMovil, resumir
from .seguridad import endpoint, error, motivo_rechazo_usuario, token_de

ESTADO_MOVIL = {
    Evidencia.Estado.PENDIENTE: 'revision',
    Evidencia.Estado.APROBADA: 'aprobada',
    Evidencia.Estado.RECHAZADA: 'rechazada',
}


# ─── Serialización ───────────────────────────────────────────────────────────

def _iniciales(usuario):
    partes = [usuario.first_name, usuario.last_name]
    return ''.join(p.strip()[:1] for p in partes if p and p.strip()).upper() or '?'


def funcionario_json(usuario):
    return {
        'id': str(usuario.pk),
        'nombre': usuario.get_full_name(),
        'nombreCorto': (usuario.first_name or '').split(' ')[0],
        'iniciales': _iniciales(usuario),
        'correo': usuario.email,
        'rol': usuario.rol,
        'cargo': usuario.cargo.nombre if usuario.cargo_id else '',
        'delegacion': usuario.delegacion.nombre if usuario.delegacion_id else '',
    }


def _evidencia_de(actividad):
    try:
        return actividad.evidencia
    except Evidencia.DoesNotExist:
        return None


def _correccion_activa(actividad):
    """Corrección solicitada por el Delegado que sigue abierta (usa el prefetch)."""
    return next((c for c in actividad.correcciones.all()
                 if c.estado in CorreccionActividad.ESTADOS_ACTIVOS), None)


def _historial_actividad(actividad, evidencia):
    eventos = []
    if evidencia is not None:
        eventos.append((evidencia.subida_en, 'Foto enviada al SGR'))
        for v in evidencia.validaciones.all():
            if v.resultado == Evidencia.Estado.APROBADA:
                eventos.append((v.registrada_en, 'Evidencia aprobada por el delegado/a'))
            else:
                texto = 'Evidencia rechazada'
                eventos.append((v.registrada_en, f'{texto}: {v.observacion}' if v.observacion else texto))
    for c in actividad.correcciones.all():
        eventos.append((c.solicitada_en, f'El delegado/a solicitó una corrección: {c.motivo}'))
    eventos.sort(key=lambda e: e[0], reverse=True)
    return [{'fecha': f.isoformat(), 'texto': t} for f, t in eventos]


ESTADO_TEXTO = {
    'sin_evidencia': 'Sin evidencia',
    'revision': 'En revisión',
    'aprobada': 'Aprobada',
    'rechazada': 'Rechazada',
}


def actividad_json(actividad):
    """Ficha completa de una actividad propia, con el motivo si fue rechazada.

    ``tipoRechazo`` distingue lo que el Funcionario puede hacer desde la app:
    ``foto`` (el Delegado rechazó la evidencia: se reenvía otra foto) o
    ``datos`` (el Delegado pidió corregir la actividad: se corrige en la web).
    """
    evidencia = _evidencia_de(actividad)
    correccion = _correccion_activa(actividad)
    estado = ESTADO_MOVIL.get(evidencia.estado, 'revision') if evidencia else 'sin_evidencia'
    motivo, tipo_rechazo, estado_texto = '', '', None
    if correccion is not None and correccion.estado == CorreccionActividad.Estado.SOLICITADA:
        estado, motivo, tipo_rechazo = 'rechazada', correccion.motivo, 'datos'
        estado_texto = 'Corrección solicitada'
    elif correccion is not None and correccion.estado == CorreccionActividad.Estado.ENVIADA:
        estado = 'revision'
    elif estado == 'rechazada':
        motivo, tipo_rechazo = evidencia.observacion, 'foto'
    return {
        'id': str(actividad.pk),
        'codigo': actividad.codigo,
        'nombre': actividad.descripcion,
        'item': actividad.item.nombre,
        'fecha': actividad.fecha.isoformat(),
        'estado': estado,
        'estadoTexto': estado_texto or ESTADO_TEXTO[estado],
        # ``observacion`` se mantiene por compatibilidad con versiones anteriores de la app.
        'observacion': motivo,
        'motivo': motivo,
        'tipoRechazo': tipo_rechazo,
        'puedeSubirEvidencia': evidencia is None,
        'puedeReenviarFoto': tipo_rechazo == 'foto',
        'tieneFoto': bool(evidencia and evidencia.archivo),
        'accion': actividad.accion,
        'contacto': actividad.contacto,
        'telefono': actividad.telefono,
        'organizacion': actividad.organizacion_nombre,
        'territorio': actividad.territorio,
        'historial': _historial_actividad(actividad, evidencia),
    }


def _actividades_de(usuario):
    return (Actividad.objects.filter(funcionario=usuario)
            .select_related('item', 'evidencia')
            .prefetch_related('correcciones',
                              Prefetch('evidencia__validaciones',
                                       queryset=Validacion.objects.order_by('-registrada_en'))))


# ─── Compromisos del Tubo ────────────────────────────────────────────────────

ESTADOS_CON_FOTO_PENDIENTE = (
    Solicitud.Estado.INGRESADO, Solicitud.Estado.PENDIENTE, Solicitud.Estado.EN_PROCESO,
)
PREFIJO_RECHAZO = 'Foto rechazada · '


def _motivo_rechazo_compromiso(solicitud):
    """Motivo del último rechazo, si la foto rechazada no se ha vuelto a enviar."""
    if solicitud.estado not in ESTADOS_CON_FOTO_PENDIENTE:
        return ''
    for movimiento in solicitud.movimientos.all():  # del más reciente al más antiguo
        if movimiento.detalle.startswith('Foto enviada'):
            return ''
        if movimiento.detalle.startswith(PREFIJO_RECHAZO):
            return movimiento.detalle[len(PREFIJO_RECHAZO):]
    return ''


def compromiso_json(solicitud, configuracion):
    motivo = _motivo_rechazo_compromiso(solicitud)
    if solicitud.estado == Solicitud.Estado.REALIZADO:
        semaforo = 'aprobada'
    elif solicitud.estado == Solicitud.Estado.POR_VERIFICAR:
        semaforo = 'revision'
    elif motivo:
        semaforo = 'rechazada'
    else:
        semaforo = 'sin_evidencia'
    return {
        'id': str(solicitud.pk),
        'codigo': solicitud.codigo,
        'nombre': solicitud.descripcion,
        'item': solicitud.item.nombre,
        'fechaLimite': solicitud.fecha_limite.isoformat(),
        'estado': solicitud.estado,
        'estadoTexto': solicitud.get_estado_display(),
        'semaforo': semaforo,
        'plazo': clasificar(solicitud.fecha_limite, solicitud.estado, configuracion=configuracion),
        'motivo': motivo,
        'puedeSubirFoto': solicitud.estado in ESTADOS_CON_FOTO_PENDIENTE,
        'revision': solicitud.revision,
        'tieneFoto': bool(solicitud.foto),
        'contacto': solicitud.contacto,
        'telefono': solicitud.telefono,
        'organizacion': solicitud.organizacion_nombre or solicitud.junta_vecinos,
        'territorio': solicitud.territorio,
        'dependencia': solicitud.dependencia,
        'actividadCodigo': solicitud.actividad.codigo if solicitud.actividad_id else '',
        'historial': [{'fecha': m.creada_en.isoformat(), 'texto': m.detalle}
                      for m in solicitud.movimientos.all()[:30]],
    }


def _compromisos_de(usuario):
    return (Solicitud.objects.filter(funcionario=usuario)
            .select_related('item', 'actividad')
            .prefetch_related(Prefetch('movimientos',
                                       queryset=MovimientoSolicitud.objects.order_by('-creada_en', '-pk'))))


def _archivo(campo):
    """Entrega una foto privada: solo la ve su dueño, sin caché compartida."""
    if not campo:
        return error('La foto no existe.', 404, codigo='no_encontrado')
    try:
        respuesta = FileResponse(campo.open('rb'))
    except (FileNotFoundError, OSError):
        return error('La foto no existe.', 404, codigo='no_encontrado')
    respuesta['Cache-Control'] = 'private, no-store'
    return respuesta


def _errores_formulario(formulario):
    return {
        campo: [detalle['message'] for detalle in detalles]
        for campo, detalles in formulario.errors.get_json_data().items()
    }


def _bloqueo_por_ausencia(usuario):
    ausencia = ausencia_activa(usuario)
    if ausencia:
        return error(
            f'Tiene una ausencia registrada hasta el {ausencia.fecha_fin:%d-%m-%Y}: '
            'no puede cargar actividades ni evidencias.', 403, codigo='ausencia')
    return None


# ─── Sesión ──────────────────────────────────────────────────────────────────

@endpoint('POST', 'DELETE', autenticado=False)
def sesion(request):
    if request.method == 'DELETE':
        # Cerrar sesión: el token se elimina; si ya no existe, igual responde 204.
        clave = token_de(request)
        if clave:
            TokenMovil.objects.filter(clave_hash=resumir(clave)).delete()
        return HttpResponse(status=204)

    try:
        datos = json.loads(request.body or b'{}')
    except (ValueError, UnicodeDecodeError):
        return error('Solicitud inválida.', 400)
    if not isinstance(datos, dict):
        return error('Solicitud inválida.', 400)

    formulario = FormularioDeAcceso(request, data={
        'username': datos.get('correo', ''), 'password': datos.get('clave', '')})
    if not formulario.is_valid():
        return error('El correo o la contraseña no son válidos.', 401, codigo='credenciales')

    usuario = formulario.get_user()
    rechazo = motivo_rechazo_usuario(usuario)
    if rechazo:
        return error(rechazo[0], 403, codigo=rechazo[1])

    usuario = Usuario.objects.select_related('cargo', 'delegacion').get(pk=usuario.pk)
    token, clave = TokenMovil.emitir(usuario)
    return JsonResponse({
        'token': clave,
        'expira': token.expira_en.isoformat(),
        'funcionario': funcionario_json(usuario),
    }, status=201)


@endpoint('GET')
def perfil(request):
    usuario = Usuario.objects.select_related('cargo', 'delegacion').get(pk=request.usuario_movil.pk)
    return JsonResponse(funcionario_json(usuario))


# ─── Actividades y evidencias ────────────────────────────────────────────────

@endpoint('GET')
def actividades(request):
    """Solo lectura: la app sube evidencias; las actividades se crean en la web."""
    consulta = _actividades_de(request.usuario_movil).order_by('-fecha', '-pk')[:200]
    return JsonResponse({'actividades': [actividad_json(a) for a in consulta]})


@endpoint('GET', 'POST')
def evidencia(request, pk):
    """GET: la foto enviada. POST: primera foto, o una nueva si el Delegado la rechazó."""
    usuario = request.usuario_movil
    actividad = _actividades_de(usuario).filter(pk=pk).first()
    if actividad is None:
        return error('La actividad no existe.', 404, codigo='no_encontrado')
    actual = _evidencia_de(actividad)
    if request.method == 'GET':
        return _archivo(actual.archivo if actual else None)

    bloqueo = _bloqueo_por_ausencia(usuario)
    if bloqueo:
        return bloqueo
    reenvio = actual is not None
    if reenvio and not actividad_json(actividad)['puedeReenviarFoto']:
        return error('La actividad ya tiene evidencia en revisión o aprobada.', 404, codigo='no_encontrado')
    formulario = (FormularioCorregir if reenvio else FormularioEntrega)(request.POST, request.FILES)
    if not formulario.is_valid():
        return error('Revise la foto de evidencia.', 400, campos=_errores_formulario(formulario))
    try:
        if reenvio:
            actual.corregir(usuario, formulario.cleaned_data['foto'])
        else:
            entregar_evidencia(
                usuario, actividad, formulario.cleaned_data['foto'],
                organizacion_id=formulario.cleaned_data.get('organizacion_id'),
                contacto_persona_id=formulario.cleaned_data.get('contacto_persona_id'))
    except ValidationError as excepcion:
        estado = 409 if reenvio or Evidencia.objects.filter(actividad=actividad).exists() else 400
        return error(' '.join(excepcion.messages), estado, codigo='conflicto' if estado == 409 else None)
    except PermissionDenied:
        return error('La actividad no existe.', 404, codigo='no_encontrado')
    except (IntegrityError, OperationalError):
        return error('La entrega cambió. Recargue antes de reintentar.', 409, codigo='conflicto')
    actividad = _actividades_de(usuario).get(pk=actividad.pk)
    return JsonResponse(actividad_json(actividad), status=201)


@endpoint('GET')
def compromisos(request):
    """Compromisos del Tubo que tienen al Funcionario como responsable."""
    configuracion = cargar_configuracion()
    consulta = _compromisos_de(request.usuario_movil).order_by('fecha_limite', 'pk')[:200]
    return JsonResponse({'compromisos': [compromiso_json(s, configuracion) for s in consulta]})


@endpoint('GET', 'POST')
def foto_compromiso(request, pk):
    """GET: la foto enviada. POST: foto del resultado, también tras un rechazo."""
    usuario = request.usuario_movil
    solicitud = _compromisos_de(usuario).filter(pk=pk).first()
    if solicitud is None:
        return error('El compromiso no existe.', 404, codigo='no_encontrado')
    if request.method == 'GET':
        return _archivo(solicitud.foto)
    if solicitud.estado not in ESTADOS_CON_FOTO_PENDIENTE:
        return error('Este compromiso no espera una foto.', 409, codigo='conflicto')
    formulario = FormularioFoto(request.POST, request.FILES)
    if not formulario.is_valid():
        return error('Revise la foto del resultado.', 400, campos=_errores_formulario(formulario))
    try:
        gestion_solicitudes.enviar_foto(usuario, pk, formulario.cleaned_data['revision'],
                                        formulario.cleaned_data['foto'])
    except ValidationError as excepcion:
        return error(' '.join(excepcion.messages), 409, codigo='conflicto')
    except (PermissionDenied, Http404):
        return error('El compromiso no existe.', 404, codigo='no_encontrado')
    except (IntegrityError, OperationalError):
        return error(gestion_solicitudes.CONFLICTO, 409, codigo='conflicto')
    solicitud = _compromisos_de(usuario).get(pk=pk)
    return JsonResponse(compromiso_json(solicitud, cargar_configuracion()), status=201)


# ─── Catálogos ───────────────────────────────────────────────────────────────

@endpoint('GET')
def items(request):
    usuario = request.usuario_movil
    consulta = Item.objects.filter(
        activo=True, cargo_id=usuario.cargo_id, delegacion_id=usuario.delegacion_id,
    ).order_by('nombre')
    return JsonResponse({'items': [{'id': str(i.pk), 'nombre': i.nombre} for i in consulta]})


@endpoint('GET')
def cabecera(request):
    """Delegados activos de la delegación del funcionario."""
    usuario = request.usuario_movil
    delegados = Usuario.objects.filter(
        rol=Rol.DELEGADO, delegacion_id=usuario.delegacion_id, is_active=True,
    ).order_by('last_name', 'first_name')
    return JsonResponse({'directivos': [{
        'id': str(d.pk),
        'nombre': d.get_full_name(),
        'cargo': 'Delegado/a',
        'iniciales': _iniciales(d),
        'correo': d.email,
    } for d in delegados]})
