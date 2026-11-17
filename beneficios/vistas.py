"""Alta, detalle y asignación de inscripciones de beneficios (S1-S3, S5, S6, S10)."""

from django.contrib import messages
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import IntegrityError
from django.http import Http404
from django.shortcuts import redirect, render
from django.views.decorators.http import require_http_methods, require_POST

from actividades.permisos import exigir_roles
from cuentas.validadores import Rol
from organizacion.comunitarias import actor_vigente

from .asignaciones import asignar_funcionario
from .formularios import FormularioAsignacion, FormularioInscripcion
from .models import Inscripcion


@exigir_roles(Rol.ADMINISTRADOR, Rol.COORDINADOR, Rol.DELEGADO)
@require_http_methods(['GET', 'POST'])
def inscribir(request):
    """Pantalla de alta; el Funcionario no crea, ni siquiera por URL directa (RN-17)."""
    actor = actor_vigente(request.user)
    if request.method == 'POST':
        if (actor.rol == Rol.DELEGADO and 'delegacion' in request.POST
                and request.POST['delegacion'] != str(actor.delegacion_id)):
            # Igual que en organizaciones comunitarias: la delegación del POST no
            # puede cambiar el alcance de la cuenta que inscribe.
            raise PermissionDenied('No puede inscribir en otra delegación.')
        form = FormularioInscripcion(request.POST, actor=actor)
        if form.is_valid():
            try:
                inscripcion = form.guardar(actor=actor)
            except ValidationError as error:
                if 'RUT ya ingresado' in ' '.join(error.messages):
                    form.add_error('rut', 'RUT ya ingresado.')
                else:
                    form.add_error(None, ' '.join(error.messages))
            except IntegrityError:
                form.add_error('rut', 'RUT ya ingresado.')
            else:
                messages.success(
                    request, f'Inscripción {inscripcion.codigo} registrada correctamente.')
                return redirect('beneficios:inscripcion_crear')
    else:
        form = FormularioInscripcion(actor=actor)
    return render(request, 'beneficios/inscripcion_form.html', {'form': form})


def inscripciones_visibles(actor):
    """Alcance de lectura del detalle: el de la delegación o el asignado (REQ-13)."""
    consulta = Inscripcion.objects.select_related(
        'persona', 'festividad', 'delegacion', 'rango_edad', 'tramo_rsh',
        'agrupacion', 'creado_por', 'funcionario_asignado', 'asignado_por')
    if actor.rol in (Rol.ADMINISTRADOR, Rol.COORDINADOR):
        return consulta
    if actor.rol == Rol.DELEGADO:
        return consulta.filter(delegacion_id=actor.delegacion_id)
    return consulta.filter(funcionario_asignado_id=actor.pk)


def obtener_inscripcion(actor, pk):
    """404 si no existe; 403 si existe pero queda fuera del alcance del actor."""
    inscripcion = inscripciones_visibles(actor).filter(pk=pk).first()
    if inscripcion is None:
        if Inscripcion.objects.filter(pk=pk).exists():
            raise PermissionDenied('La inscripción no está a su alcance.')
        raise Http404('La inscripción no existe.')
    return inscripcion


def contexto_detalle(actor, inscripcion, form=None):
    # La acción de asignar se ofrece solo al Delegado de esa delegación y
    # mientras no haya entrega registrada (RN-18).
    puede_asignar = (actor.rol == Rol.DELEGADO
                     and actor.delegacion_id == inscripcion.delegacion_id
                     and inscripcion.permite_asignar())
    if puede_asignar and form is None:
        form = FormularioAsignacion(inscripcion=inscripcion)
    return {'inscripcion': inscripcion,
            'form_asignacion': form if puede_asignar else None}


@exigir_roles(Rol.ADMINISTRADOR, Rol.COORDINADOR, Rol.DELEGADO, Rol.FUNCIONARIO)
@require_http_methods(['GET'])
def detalle(request, pk):
    """Datos de la inscripción, su estado y la asignación actual."""
    actor = actor_vigente(request.user)
    inscripcion = obtener_inscripcion(actor, pk)
    return render(request, 'beneficios/inscripcion_detalle.html',
                  contexto_detalle(actor, inscripcion))


@exigir_roles(Rol.DELEGADO)
@require_POST
def asignar(request, pk):
    """Asignación desde el detalle; los demás roles reciben 403 por URL directa."""
    actor = actor_vigente(request.user)
    inscripcion = obtener_inscripcion(actor, pk)
    form = FormularioAsignacion(request.POST, inscripcion=inscripcion)
    if form.is_valid():
        try:
            asignar_funcionario(
                inscripcion, funcionario=form.cleaned_data['funcionario'], actor=actor)
        except ValidationError as error:
            form.add_error('funcionario', ' '.join(error.messages))
        else:
            messages.success(request, (
                f'Inscripción {inscripcion.codigo} asignada a '
                f'{form.cleaned_data["funcionario"].get_full_name()}.'))
            return redirect('beneficios:inscripcion_detalle', pk=inscripcion.pk)
    return render(request, 'beneficios/inscripcion_detalle.html',
                  contexto_detalle(actor, inscripcion, form))
