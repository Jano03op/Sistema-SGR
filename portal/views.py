"""Vistas de lectura; toda mutación permanece en Actividades e Indicadores."""
from django.shortcuts import get_object_or_404, redirect
from django.views.decorators.http import require_GET

from actividades.permisos import exigir_roles
from cuentas.validadores import Rol
from organizacion.models import Delegacion

from . import selectores
from .presentacion import render_portal


@exigir_roles(*Rol.values)
@require_GET
def inicio(request):
    destinos = {Rol.FUNCIONARIO: 'portal:perfil', Rol.DELEGADO: 'portal:dashboard',
                Rol.COORDINADOR: 'portal:delegaciones', Rol.ADMINISTRADOR: 'portal:panel_admin'}
    return redirect(destinos[request.user.rol])


@exigir_roles(Rol.FUNCIONARIO)
@require_GET
def perfil(request):
    periodo = selectores.periodo_consulta(request.GET)
    return render_portal(request, 'portal/perfil.html', periodo,
                         selectores.perfil(request.user, periodo))


@exigir_roles(Rol.DELEGADO)
@require_GET
def dashboard(request):
    periodo = selectores.periodo_consulta(request.GET)
    contexto = selectores.equipo_delegacion(request.user.delegacion_id, periodo)
    contexto['conteos'] = selectores.conteos(selectores.en_periodo(
        selectores.actividades_visibles(request.user), periodo))
    return render_portal(request, 'portal/dashboard.html', periodo, contexto)


@exigir_roles(Rol.DELEGADO)
@require_GET
def funcionario_detalle(request, pk):
    persona = selectores.funcionario_delegacion(request.user, pk)
    periodo = selectores.periodo_consulta(request.GET)
    return render_portal(request, 'portal/funcionario_detalle.html', periodo,
                         selectores.perfil(persona, periodo))


@exigir_roles(Rol.COORDINADOR, Rol.ADMINISTRADOR)
@require_GET
def delegaciones(request):
    periodo = selectores.periodo_consulta(request.GET)
    return render_portal(request, 'portal/delegaciones.html', periodo,
                         {'resumen': selectores.resumen_global(periodo)})


@exigir_roles(Rol.COORDINADOR, Rol.ADMINISTRADOR)
@require_GET
def delegacion_detalle(request, pk):
    delegacion = get_object_or_404(Delegacion, pk=pk)
    periodo = selectores.periodo_consulta(request.GET)
    return render_portal(request, 'portal/delegacion_detalle.html', periodo,
                         {'resumen': selectores.resumen_global(periodo, delegacion.pk),
                          'delegacion': delegacion})


@exigir_roles(Rol.ADMINISTRADOR)
@require_GET
def panel_admin(request):
    return render_portal(request, 'portal/panel_admin.html', selectores.periodo_consulta(request.GET), {})


@exigir_roles(*Rol.values)
@require_GET
def tubo(request):
    periodo = selectores.periodo_consulta(request.GET)
    return render_portal(request, 'portal/el_tubo.html', periodo,
                         selectores.tubo(request.user, periodo, request.GET))
