"""Pantalla de asignaciones individuales (S1-S3, S6-S7): una persona a la vez.

Reutiliza la selección de período de la pantalla de metas: un único período abierto por
defecto y los períodos del historial en solo lectura. La lectura y el guardado pasan
exclusivamente por la API pública de ``indicadores.asignaciones``; la vista no calcula
ponderaciones ni escribe filas por su cuenta.
"""
from types import SimpleNamespace

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import DatabaseError
from django.shortcuts import redirect, render
from django.urls import reverse
from django.views.decorators.http import require_http_methods

from actividades.selectores import funcionarios_asignables, items_asignables
from cuentas.validadores import Rol
from organizacion.models import Delegacion

from .asignaciones import (MENSAJE_FUNCIONARIO, copiar_asignaciones_iniciales,
                           guardar_asignaciones, leer_asignaciones)
from .formularios import FormularioAsignaciones
from .models import Periodo
from .permisos import actor_activo

MENSAJE_CERRADO = 'Solo se pueden editar las asignaciones de un período abierto.'


@login_required
@require_http_methods(['GET', 'POST'])
def asignaciones(request):
    es_admin = request.user.rol == Rol.ADMINISTRADOR
    if es_admin:
        actor_activo(request.user, Rol.ADMINISTRADOR)
    else:
        actor_activo(request.user, Rol.DELEGADO)
    datos = request.POST if request.method == 'POST' else request.GET
    delegaciones = list(Delegacion.objects.filter(activa=True).order_by('nombre')) if es_admin else []
    if es_admin:
        delegacion = next((d for d in delegaciones if str(d.pk) == datos.get('delegacion', '')),
                          delegaciones[0] if delegaciones else None)
    else:
        delegacion = request.user.delegacion       # el Delegado trabaja siempre en la suya
    seleccion = datos.get('periodo', '')
    abiertos = list(Periodo.objects.filter(abierto=True)[:2])
    periodo = (Periodo.objects.filter(pk=int(seleccion)).first() if seleccion.isdecimal()
               else (abiertos[0] if len(abiertos) == 1 else None))
    personas = list(funcionarios_asignables(_alcance(delegacion))) if delegacion else []
    cargo_pedido = datos.get('cargo', '')
    cargo_id = int(cargo_pedido) if cargo_pedido.isdecimal() else None
    pedido = datos.get('funcionario', '')
    elegido = next((persona for persona in personas if str(persona.pk) == pedido), None)
    if pedido.isdecimal() and elegido is None:
        raise PermissionDenied(MENSAJE_FUNCIONARIO)     # pidió una persona fuera de su alcance
    # La persona explícita manda sobre un cargo viejo; sin persona no se elige a nadie.
    cargo_id = None if elegido else cargo_id
    if cargo_id:
        # Filtra la lista ya autorizada: un cargo ajeno o inexistente no amplía el alcance.
        personas = [persona for persona in personas if persona.cargo_id == cargo_id]
    funcionario = elegido
    asignaciones, items = {}, []
    if funcionario and periodo:
        asignaciones = {fila.item_id: fila for fila in leer_asignaciones(
            request.user, funcionario, periodo, delegacion=delegacion if es_admin else None)}
        items = list(items_asignables(_alcance(delegacion)).filter(cargo_id=funcionario.cargo_id))
    editable = bool(funcionario and periodo and periodo.abierto)
    # La copia masiva es de toda la delegación: no depende de la persona elegida.
    puede_copiar = bool(periodo and periodo.abierto)
    formulario = error = None
    if editable:
        formulario = FormularioAsignaciones(
            items, asignaciones, request.POST if request.method == 'POST' else None)
    if request.method == 'POST':
        accion = request.POST.get('accion')
        try:
            if not puede_copiar:
                raise ValidationError(MENSAJE_CERRADO)
            if accion == 'copiar':
                creadas = copiar_asignaciones_iniciales(
                    request.user, periodo, delegacion=delegacion if es_admin else None)
                # La copia es por funcionario: se cuentan personas, no filas de metas.
                completados = len({fila.funcionario_id for fila in creadas})
                messages.success(request, (
                    f'Se completaron las asignaciones faltantes de {completados} funcionario(s) '
                    'de esta delegación.'
                    if completados else 'No hubo cambios: todos los funcionarios ya tenían asignaciones.'))
                return redirect(_destino(delegacion, funcionario, periodo, es_admin, cargo_id))
            if not editable:
                raise ValidationError(MENSAJE_CERRADO)
            if accion != 'guardar' or not formulario.is_valid():
                raise ValidationError([mensaje for errores in formulario.errors.values()
                                       for mensaje in errores])
            guardar_asignaciones(request.user, funcionario, periodo, formulario.valores,
                                 delegacion=delegacion if es_admin else None)
            messages.success(request, 'Asignaciones guardadas correctamente.')
            return redirect(_destino(delegacion, funcionario, periodo, es_admin, cargo_id))
        except ValidationError as exc:
            error = ' '.join(exc.messages)
        except DatabaseError:
            error = 'Conflicto al guardar; recargue y vuelva a intentar.'
    filas = _armar_filas(items, asignaciones, formulario, editable)
    return render(request, 'indicadores/asignaciones.html', {
        'delegaciones': delegaciones, 'delegacion': delegacion, 'es_admin': es_admin,
        'periodos': Periodo.objects.order_by('-fecha_inicio'), 'periodo': periodo,
        'personas': personas, 'funcionario': funcionario, 'editable': editable,
        'cargo': cargo_id, 'puede_copiar': puede_copiar,
        'tiene_asignaciones': bool(asignaciones),
        'formulario': formulario, 'filas': filas, 'error': error,
        'total_peso': sum(fila.peso for fila in asignaciones.values()),
    }, status=400 if error else 200)


def _alcance(delegacion):
    """Alcance mínimo para reutilizar los helpers públicos de personas e ítems."""
    return SimpleNamespace(delegacion_id=delegacion.pk)


def _armar_filas(items, asignaciones, formulario, editable):
    """Una fila por ítem activo y otra por ítem inactivo con su ponderación fija.

    Los ítems inactivos solo aparecen cuando ya tienen asignación: su peso se conserva sin
    campo editable y cuenta para el 100 % que exige la API.
    """
    filas = [SimpleNamespace(item=item, asignacion=asignaciones.get(item.pk), editable=editable,
                             campo_peso=formulario[f'peso_{item.pk}'] if editable else None,
                             campo_objetivo=formulario[f'objetivo_{item.pk}'] if editable else None)
             for item in items]
    filas += [SimpleNamespace(item=fila.item, asignacion=fila, editable=False,
                              campo_peso=None, campo_objetivo=None)
              for fila in sorted((fila for fila in asignaciones.values() if not fila.item.activo),
                                 key=lambda fila: (fila.item.nombre, fila.item_id))]
    return filas


def _destino(delegacion, funcionario, periodo, es_admin, cargo_id=None):
    """Vuelve a la misma persona y período después de guardar o copiar."""
    partes = []
    if es_admin and delegacion:
        partes.append(f'delegacion={delegacion.pk}')
    if cargo_id:
        partes.append(f'cargo={cargo_id}')
    if funcionario:
        partes.append(f'funcionario={funcionario.pk}')
    if periodo:
        partes.append(f'periodo={periodo.pk}')
    destino = reverse('indicadores:asignaciones')
    return f'{destino}?{"&".join(partes)}' if partes else destino
