"""Alta de inscripciones de beneficios (S1-S3, S5, S10)."""

from django.contrib import messages
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import IntegrityError
from django.shortcuts import redirect, render
from django.views.decorators.http import require_http_methods

from actividades.permisos import exigir_roles
from cuentas.validadores import Rol
from organizacion.comunitarias import actor_vigente

from .formularios import FormularioInscripcion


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
