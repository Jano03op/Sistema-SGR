from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods, require_safe

from .felicitaciones_reclamos import CAMPOS, actor_vigente, crear, registros_visibles
from .formularios_felicitaciones_reclamos import FelicitacionReclamoForm


@login_required
@require_safe
def lista(request):
    actor = actor_vigente(request.user)
    q = request.GET.get('q', '').strip()
    registros = registros_visibles(actor)
    if q:
        registros = registros.filter(Q(asunto__icontains=q) | Q(descripcion__icontains=q) | Q(procedencia__icontains=q))
    pagina = Paginator(registros, 25).get_page(request.GET.get('page'))
    return render(request, 'organizacion/felicitacion_reclamo_list.html', {'actor': actor, 'pagina': pagina, 'q': q})


@login_required
@require_safe
def detalle(request, pk):
    actor = actor_vigente(request.user)
    registro = get_object_or_404(registros_visibles(actor), pk=pk)
    return render(request, 'organizacion/felicitacion_reclamo_detail.html', {'registro': registro})


@login_required
@require_http_methods(['GET', 'POST'])
def formulario(request):
    actor_vigente(request.user, escritura=True)
    form = FelicitacionReclamoForm(request.POST if request.method == 'POST' else None)
    if request.method == 'POST':
        if set(request.POST) - CAMPOS - {'csrfmiddlewaretoken'} or request.FILES:
            form.is_valid()
            form.add_error(None, 'Se enviaron campos no permitidos.')
        elif form.is_valid():
            try:
                registro = crear(request.user, form.cleaned_data)
            except ValidationError as error:
                form.add_error(None, error)
            else:
                messages.success(request, 'Registro guardado correctamente.')
                return redirect('organizacion:felicitacion_reclamo_detail', pk=registro.pk)
    return render(request, 'organizacion/felicitacion_reclamo_form.html', {'form': form})
