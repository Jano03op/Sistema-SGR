"""Vistas de lectura; toda mutación permanece en Actividades e Indicadores."""
from django.contrib import messages
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_GET, require_POST

from actividades.permisos import exigir_roles
from cuentas.models import Usuario
from cuentas.validadores import Rol
from organizacion.felicitaciones_reclamos import actor_vigente
from organizacion.models import Delegacion

from . import resumenes, selectores
from . import ficha_coordinador as ficha_funcionario
from .presentacion import render_agenda


@exigir_roles(*Rol.values)
@require_GET
def inicio(request):
    destinos = {Rol.FUNCIONARIO: 'agenda:perfil', Rol.DELEGADO: 'cuentas:inicio',
                Rol.COORDINADOR: 'agenda:delegaciones', Rol.ADMINISTRADOR: 'agenda:panel_admin'}
    return redirect(destinos[request.user.rol])


@exigir_roles(Rol.FUNCIONARIO)
@require_GET
def perfil(request):
    periodo = selectores.periodo_consulta(request.GET)
    contexto = ficha_funcionario.ficha(request.user, periodo, actor=request.user)
    return render_agenda(request, 'agenda/perfil.html', periodo, contexto)


@exigir_roles(Rol.DELEGADO)
@require_GET
def dashboard(request):
    # El tablero detallado ahora forma parte del inicio del delegado.
    from cuentas.views import contexto_inicio_delegado
    return render(request, 'cuentas/home_delegado.html', contexto_inicio_delegado(request))


@exigir_roles(Rol.DELEGADO)
@require_GET
def dashboard_analitico(request):
    from .dashboard_delegado import contexto_dashboard

    return render(request, 'agenda/dashboard_delegado_analitico.html',
                  contexto_dashboard(request.user, request.GET))


@exigir_roles(Rol.DELEGADO)
@require_GET
def funcionario_detalle(request, pk):
    """Conserva el alcance de la ficha y protege las nuevas listas detalladas."""
    persona = selectores.funcionario_delegacion(request.user, pk)
    periodo = selectores.periodo_consulta(request.GET)
    ver_ausencias = bool(persona.delegacion_id and persona.delegacion.activa)
    try:
        actor_registros = actor_vigente(request.user, escritura=False)
    except PermissionDenied:
        actor_registros = None
    ver_registros = bool(actor_registros and actor_registros.delegacion_id == persona.delegacion_id)
    contexto = ficha_funcionario.ficha(persona, periodo, actor=actor_registros or request.user,
                                        ver_ausencias=ver_ausencias, ver_registros=ver_registros)
    return render_agenda(request, 'agenda/funcionario_detalle.html', periodo, contexto)


@exigir_roles(Rol.COORDINADOR)
@require_GET
def ficha_coordinador(request, delegacion_id, funcionario_id):
    """Ficha resumen de solo lectura del funcionario (T1): exclusiva del Coordinador.

    La delegación de la ruta acota la persona: un funcionario de otra delegación
    (o alguien de otro rol) no existe aquí y responde 404, sin revelar la causa del
    desajuste. La ruta, el legado del Delegado y la plantilla se mantienen intactos.
    """
    persona = get_object_or_404(Usuario.objects.select_related('cargo', 'delegacion'),
                                pk=funcionario_id, delegacion_id=delegacion_id,
                                rol=Rol.FUNCIONARIO)
    periodo = selectores.periodo_consulta(request.GET)
    contexto = ficha_funcionario.ficha(persona, periodo, actor=request.user)
    return render_agenda(request, 'agenda/ficha_coordinador.html', periodo, contexto)


@exigir_roles(Rol.COORDINADOR, Rol.ADMINISTRADOR)
@require_GET
def delegaciones(request):
    periodo = selectores.periodo_consulta(request.GET)
    return render_agenda(request, 'agenda/delegaciones.html', periodo,
                         resumenes.contexto(periodo, request.GET))


@exigir_roles(Rol.COORDINADOR, Rol.ADMINISTRADOR)
@require_GET
def delegacion_detalle(request, pk):
    delegacion = get_object_or_404(Delegacion, pk=pk)
    periodo = selectores.periodo_consulta(request.GET)
    return render_agenda(request, 'agenda/delegacion_detalle.html', periodo,
                         {**resumenes.contexto(periodo, request.GET, delegacion.pk),
                          'delegacion': delegacion})


@exigir_roles(Rol.ADMINISTRADOR)
@require_GET
def panel_admin(request):
    return render_agenda(request, 'agenda/panel_admin.html', selectores.periodo_consulta(request.GET), {})


@exigir_roles(*Rol.values)
@require_GET
def tubo(request):
    periodo = selectores.periodo_consulta(request.GET)
    contexto = selectores.tubo(request.user, periodo, request.GET)
    if 'actividades' in contexto:  # lista de filas (los roles globales reciben solo agregados)
        pagina = Paginator(contexto['actividades'], 20).get_page(request.GET.get('pagina'))
        contexto['actividades'] = contexto['pagina'] = pagina
    return render_agenda(request, 'agenda/el_tubo.html', periodo, contexto)


@exigir_roles(*Rol.values)
@require_POST
def retirar_compromiso(request, pk):
    """S23d: marca el compromiso como «Retirado» del listado público del Tubo.

    POST con CSRF; fuera del alcance responde 404 y un compromiso ya realizado
    se rechaza con mensaje, sin tocar el registro ni su historial."""
    from .retiro_compromiso import retirar_del_tubo

    try:
        retirar_del_tubo(request.user, pk)
    except ValidationError as error:
        messages.error(request, " ".join(error.messages))
    else:
        messages.success(request, "Compromiso retirado del Tubo. Queda visible en Mis compromisos.")
    if request.user.rol in (Rol.COORDINADOR, Rol.ADMINISTRADOR):
        return redirect(reverse('agenda:tubo'))
    return redirect(f"{reverse('agenda:tubo')}?seccion=compromisos")
