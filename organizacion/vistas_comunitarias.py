from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.paginator import Paginator
from django.db import IntegrityError
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from cuentas.servicios import _identidad_serializada
from cuentas.validadores import Rol
from .comunitarias import actor_vigente, objetivo_autorizado
from .formularios_comunitarias import OrganizacionComunitariaForm, PersonaDirectivaForm
from .models import CategoriaOrganizacion, Delegacion, OrganizacionComunitaria, PersonaDirectiva


@login_required
def lista(request):
    actor = actor_vigente(request.user)
    organizaciones = OrganizacionComunitaria.objects.select_related('delegacion').all()
    q = request.GET.get('q', '').strip()
    estado = request.GET.get('estado', '')
    delegacion = request.GET.get('delegacion', '')
    categoria = request.GET.get('categoria', '')
    categorias = CategoriaOrganizacion.objects.all()
    if q:
        organizaciones = organizaciones.filter(Q(nombre__icontains=q) | Q(numero_registro_pj__icontains=q) |
                                                Q(registro_directorio__icontains=q))
    if estado in ('activo', 'inactivo'):
        organizaciones = organizaciones.filter(activa=estado == 'activo')
    if delegacion.isdigit():
        organizaciones = organizaciones.filter(delegacion_id=delegacion)
    if categoria == 'sin_clasificar':
        organizaciones = organizaciones.filter(categoria__isnull=True)
    elif categoria.isdigit():
        organizaciones = organizaciones.filter(categoria_id=categoria)
    pagina = Paginator(organizaciones, 50).get_page(request.GET.get('page'))
    return render(request, 'organizacion/comunitaria_list.html', {
        'organizaciones': pagina, 'pagina': pagina, 'delegaciones': Delegacion.objects.all(),
        'categorias': categorias, 'q': q, 'estado': estado, 'delegacion': delegacion,
        'categoria': categoria, 'actor': actor,
    })


JERARQUIA_CARGOS = tuple(cargo for cargo, _ in PersonaDirectiva.Cargo.choices)


def _puede_editar(actor, organizacion):
    if actor.rol in (Rol.DELEGADO, Rol.FUNCIONARIO):
        return organizacion.delegacion_id == actor.delegacion_id
    return True


def _contexto_organizacion(organizacion, actor, form_directiva=None):
    directiva = sorted(organizacion.directiva.all(),
                       key=lambda persona: JERARQUIA_CARGOS.index(persona.cargo))
    return {'organizacion': organizacion, 'actor': actor, 'directiva': directiva,
            'puede_editar': _puede_editar(actor, organizacion),
            'form_directiva': form_directiva or PersonaDirectivaForm()}


def _organizacion_autorizada(request, pk, *, bloqueo=False):
    actor = actor_vigente(request.user, escritura=True, bloqueo=bloqueo)
    if bloqueo:
        organizacion = objetivo_autorizado(actor, pk)
    else:
        organizacion = get_object_or_404(OrganizacionComunitaria, pk=pk)
        if actor.rol in (Rol.DELEGADO, Rol.FUNCIONARIO) and organizacion.delegacion_id != actor.delegacion_id:
            raise PermissionDenied('La organización pertenece a otra delegación.')
    return actor, organizacion


@login_required
def detalle(request, pk):
    actor = actor_vigente(request.user)
    organizacion = get_object_or_404(
        OrganizacionComunitaria.objects.select_related('delegacion'), pk=pk)
    return render(request, 'organizacion/comunitaria_detail.html',
                  _contexto_organizacion(organizacion, actor))


@login_required
@require_POST
def directiva_crear(request, pk):
    with _identidad_serializada(request.user):
        actor, organizacion = _organizacion_autorizada(request, pk, bloqueo=True)
        form = PersonaDirectivaForm(request.POST)
        if form.is_valid():
            persona = form.save(commit=False)
            persona.organizacion = organizacion
            try:
                persona.save()
            except ValidationError as error:
                form.add_error(None, error)
                return render(request, 'organizacion/comunitaria_detail.html',
                              _contexto_organizacion(organizacion, actor, form), status=200)
            messages.success(request, 'Persona agregada a la directiva.')
            return redirect('organizacion:comunitaria_detail', pk=organizacion.pk)
        return render(request, 'organizacion/comunitaria_detail.html',
                      _contexto_organizacion(organizacion, actor, form), status=200)


@login_required
def directiva_editar(request, pk, persona):
    if request.method != 'POST':
        actor, organizacion = _organizacion_autorizada(request, pk)
        registro = get_object_or_404(PersonaDirectiva, pk=persona, organizacion=organizacion)
        return render(request, 'organizacion/comunitaria_directiva_form.html',
                      {'organizacion': organizacion, 'persona': registro,
                       'form': PersonaDirectivaForm(instance=registro)})
    with _identidad_serializada(request.user):
        actor, organizacion = _organizacion_autorizada(request, pk, bloqueo=True)
        registro = get_object_or_404(PersonaDirectiva, pk=persona, organizacion=organizacion)
        form = PersonaDirectivaForm(request.POST, instance=registro)
        if form.is_valid():
            try:
                form.save()
            except ValidationError as error:
                form.add_error(None, error)
            else:
                messages.success(request, 'Persona de la directiva actualizada.')
                return redirect('organizacion:comunitaria_detail', pk=organizacion.pk)
        return render(request, 'organizacion/comunitaria_directiva_form.html',
                      {'organizacion': organizacion, 'persona': registro, 'form': form})


@login_required
@require_POST
def directiva_quitar(request, pk, persona):
    with _identidad_serializada(request.user):
        actor, organizacion = _organizacion_autorizada(request, pk, bloqueo=True)
        registro = get_object_or_404(PersonaDirectiva, pk=persona, organizacion=organizacion)
        registro.delete()
    messages.success(request, 'Persona quitada de la directiva.')
    return redirect('organizacion:comunitaria_detail', pk=organizacion.pk)


@login_required
def formulario(request, pk=None):
    actor = actor_vigente(request.user, escritura=True)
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
        objeto = objetivo_autorizado(actor, pk)
        objeto.activa = activa
        objeto.save(update_fields=['activa'])
    messages.success(request, 'Estado de la organización actualizado.')
    if request.POST.get('volver') == 'ficha':
        return redirect('organizacion:comunitaria_detail', pk=objeto.pk)
    return redirect('organizacion:comunitaria_list')
