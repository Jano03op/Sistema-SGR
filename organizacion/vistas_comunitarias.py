from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import IntegrityError
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from cuentas.models import ausencia_activa
from cuentas.servicios import _identidad_serializada
from cuentas.validadores import Rol
from .comunitarias import actor_vigente, objetivo_autorizado
from .formularios_comunitarias import OrganizacionComunitariaForm
from .models import Delegacion, OrganizacionComunitaria


@login_required
def lista(request):
    actor = actor_vigente(request.user)
    esta_ausente = bool(actor.rol == Rol.FUNCIONARIO and ausencia_activa(actor))
    organizaciones = OrganizacionComunitaria.objects.select_related('delegacion').all()
    q = request.GET.get('q', '').strip()
    estado = request.GET.get('estado', '')
    delegacion = request.GET.get('delegacion', '')
    if q:
        organizaciones = organizaciones.filter(nombre__icontains=q)
    if estado in ('activo', 'inactivo'):
        organizaciones = organizaciones.filter(activa=estado == 'activo')
    if delegacion.isdigit():
        organizaciones = organizaciones.filter(delegacion_id=delegacion)
    return render(request, 'organizacion/comunitaria_list.html', {
        'organizaciones': organizaciones, 'delegaciones': Delegacion.objects.all(),
        'q': q, 'estado': estado, 'delegacion': delegacion, 'actor': actor,
        'esta_ausente': esta_ausente,
    })


@login_required
def formulario(request, pk=None):
    actor = actor_vigente(request.user, escritura=True)
    if actor.rol == Rol.FUNCIONARIO and ausencia_activa(actor):
        raise PermissionDenied('Usted se encuentra en período de ausencia justificada. No puede registrar ni modificar organizaciones.')
    objeto = get_object_or_404(OrganizacionComunitaria, pk=pk) if pk else None
    if objeto and actor.rol in (Rol.DELEGADO, Rol.FUNCIONARIO) and objeto.delegacion_id != actor.delegacion_id:
        raise PermissionDenied('La organización pertenece a otra delegación.')
    if request.method != 'POST':
        form = OrganizacionComunitariaForm(instance=objeto, actor=actor)
    else:
        form = None
        try:
            with _identidad_serializada(request.user):
                actor = actor_vigente(request.user, escritura=True, bloqueo=True)
                objeto = objetivo_autorizado(actor, pk) if pk else None
                if actor.rol in (Rol.DELEGADO, Rol.FUNCIONARIO) and 'delegacion' in request.POST and request.POST['delegacion'] != str(actor.delegacion_id):
                    raise PermissionDenied('No puede cambiar la delegación responsable.')
                form = OrganizacionComunitariaForm(request.POST, instance=objeto, actor=actor)
                if form.is_valid():
                    organizacion = form.save(commit=False)
                    if actor.rol in (Rol.DELEGADO, Rol.FUNCIONARIO):
                        organizacion.delegacion_id = actor.delegacion_id
                    else:
                        delegacion = Delegacion.objects.select_for_update().filter(pk=organizacion.delegacion_id, activa=True).first()
                        if not delegacion:
                            form.add_error('delegacion', 'Seleccione una delegación activa.')
                    if not form.errors:
                        organizacion.save()
                        messages.success(request, 'Organización guardada correctamente.')
                        return redirect('organizacion:comunitaria_list')
        except IntegrityError:
            form.add_error('nombre', 'Ya existe una organización con ese nombre.')
        except ValidationError as error:
            if hasattr(error, 'error_dict') and 'clave_nombre' in error.error_dict:
                form.add_error('nombre', 'Ya existe una organización con ese nombre.')
            else:
                form.add_error(None, error)
    return render(request, 'organizacion/comunitaria_form.html', {'form': form, 'object': objeto})


@login_required
@require_POST
def estado(request, pk, activa):
    with _identidad_serializada(request.user):
        actor = actor_vigente(request.user, escritura=True, bloqueo=True)
        if actor.rol == Rol.FUNCIONARIO and ausencia_activa(actor):
            raise PermissionDenied('Usted se encuentra en período de ausencia justificada.')
        objeto = objetivo_autorizado(actor, pk)
        objeto.activa = activa
        objeto.save(update_fields=['activa'])
    messages.success(request, 'Estado de la organización actualizado.')
    return redirect('organizacion:comunitaria_list')
