from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.db import DatabaseError
from django.shortcuts import redirect, render
from django.views.decorators.http import require_http_methods
from cuentas.validadores import Rol
from .formularios import FilasMetas, PeriodoFormulario, SeleccionPauta
from .models import Periodo
from .permisos import actor_activo
from .selectores import metas_del_grupo
from .servicios import gestionar_periodo, guardar_pauta


@login_required
@require_http_methods(['GET', 'POST'])
def pautas(request):
    actor = actor_activo(request.user, Rol.DELEGADO)
    seleccion = SeleccionPauta(request.POST if request.method == 'POST' else request.GET or None)
    filas = FilasMetas(prefix='filas')
    error = None
    valido = seleccion.is_valid()
    if request.method == 'POST':
        filas = FilasMetas(request.POST, prefix='filas')
        try:
            if (request.POST.get('accion') != 'guardar' or 'delegacion' in request.POST
                    or not valido or not filas.is_valid()):
                raise ValidationError('Revise el cargo, período y las filas de la pauta.')
            guardar_pauta(actor, **seleccion.cleaned_data, datos=request.POST)
            return redirect('indicadores:pautas')
        except ValidationError as exc:
            error = ' '.join(exc.messages)
        except DatabaseError:
            error = 'Conflicto al guardar; recargue y vuelva a intentar.'
    elif valido:
        filas = FilasMetas(prefix='filas', initial=[{'meta': m.pk, 'nombre': m.item.nombre,
            'peso': m.peso, 'objetivo': m.objetivo}
            for m in metas_del_grupo(actor, **seleccion.cleaned_data)])
    return render(request, 'indicadores/gestion_pautas.html',
        {'seleccion': seleccion, 'filas': filas, 'error': error}, status=400 if error else 200)


@login_required
@require_http_methods(['GET', 'POST'])
def periodos(request):
    actor_activo(request.user, Rol.ADMINISTRADOR)
    formulario = PeriodoFormulario(request.POST if request.method == 'POST' else None)
    error = None
    if request.method == 'POST':
        accion = request.POST.get('accion')
        try:
            if accion == 'crear' and not formulario.is_valid():
                raise ValidationError([str(e) for errores in formulario.errors.values() for e in errores])
            gestionar_periodo(request.user, accion, formulario, request.POST.get('periodo'))
            return redirect('indicadores:periodos')
        except ValidationError as exc:
            error = ' '.join(exc.messages)
        except DatabaseError:
            error = 'Conflicto al guardar; recargue y vuelva a intentar.'
    return render(request, 'indicadores/gestion_periodos.html', {'formulario': formulario,
        'periodos': Periodo.objects.order_by('-fecha_inicio'), 'error': error}, status=400 if error else 200)
