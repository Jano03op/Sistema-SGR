import os

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.db.models import Q
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods, require_safe

from agenda.reconocimientos_selectores import alertas_reclamos

from .felicitaciones_reclamos import (CAMPOS, CAMPOS_META, actor_vigente, crear, filas_metas,
                                      fijar_meta, registros_visibles)
from .formularios_felicitaciones_reclamos import FelicitacionReclamoForm, MetaFelicitacionReclamoForm


@login_required
@require_safe
def lista(request):
    actor = actor_vigente(request.user)
    q = request.GET.get('q', '').strip()
    registros = registros_visibles(actor)
    if q:
        registros = registros.filter(Q(asunto__icontains=q) | Q(descripcion__icontains=q) | Q(procedencia__icontains=q))
    pagina = Paginator(registros, 25).get_page(request.GET.get('page'))
    return render(request, 'organizacion/felicitacion_reclamo_list.html',
                  {'actor': actor, 'pagina': pagina, 'q': q,
                   'alertas': alertas_reclamos(actor)})


@login_required
@require_safe
def detalle(request, pk):
    actor = actor_vigente(request.user)
    registro = get_object_or_404(registros_visibles(actor), pk=pk)
    return render(request, 'organizacion/felicitacion_reclamo_detail.html', {'registro': registro})


@login_required
@require_safe
def respaldo(request, pk):
    """Respaldo privado: solo se entrega a quien puede ver el registro, nunca por MEDIA público."""
    actor = actor_vigente(request.user)
    registro = get_object_or_404(registros_visibles(actor), pk=pk)
    if not registro.respaldo:
        raise Http404('El registro no tiene respaldo adjunto.')
    extension = os.path.splitext(registro.respaldo.name)[1].lower()
    return FileResponse(registro.respaldo.open('rb'), as_attachment=False, filename=f'respaldo{extension}')


@login_required
@require_http_methods(['GET', 'POST'])
def formulario(request):
    vigente = actor_vigente(request.user, escritura=True)
    form = FelicitacionReclamoForm(vigente, request.POST if request.method == 'POST' else None,
                                   request.FILES or None)
    if request.method == 'POST':
        # Un input de archivo vacío viaja como respaldo='' en multipart (transporte del navegador,
        # no un campo forjado); un respaldo con texto sigue siendo un campo no permitido.
        forjados = set(request.POST) - CAMPOS - {'csrfmiddlewaretoken', 'respaldo'}
        if any(request.POST.getlist('respaldo')):
            forjados.add('respaldo')
        if forjados or set(request.FILES) - {'respaldo'}:
            form.is_valid()
            form.add_error(None, 'Se enviaron campos no permitidos.')
        elif form.is_valid():
            datos = {campo: form.cleaned_data[campo] for campo in CAMPOS}
            try:
                registro = crear(request.user, datos, form.cleaned_data.get('respaldo'))
            except ValidationError as error:
                form.add_error(None, error)
            else:
                messages.success(request, 'Registro guardado correctamente.')
                return redirect('organizacion:felicitacion_reclamo_detail', pk=registro.pk)
    return render(request, 'organizacion/felicitacion_reclamo_form.html', {'form': form})


@login_required
@require_safe
def metas(request):
    actor = actor_vigente(request.user)
    return render(request, 'organizacion/felicitacion_reclamo_metas.html',
                  {'actor': actor, 'filas': filas_metas(actor)})


@login_required
@require_http_methods(['GET', 'POST'])
def metas_formulario(request):
    vigente = actor_vigente(request.user, escritura=True)
    form = MetaFelicitacionReclamoForm(vigente, request.POST if request.method == 'POST' else None)
    if request.method == 'POST':
        if set(request.POST) - CAMPOS_META - {'csrfmiddlewaretoken'}:
            form.is_valid()
            form.add_error(None, 'Se enviaron campos no permitidos.')
        elif form.is_valid():
            try:
                fijar_meta(request.user, form.cleaned_data)
            except ValidationError as error:
                form.add_error(None, error)
            else:
                messages.success(request, 'Meta trimestral guardada correctamente.')
                return redirect('organizacion:meta_felicitacion_reclamo_list')
    return render(request, 'organizacion/felicitacion_reclamo_meta_form.html',
                  {'form': form, 'filas': filas_metas(vigente)})
