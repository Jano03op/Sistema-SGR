from django.contrib import messages
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect
from django.views.decorators.http import require_POST

from cuentas.validadores import Rol
from organizacion.models import Cargo

from .. import actividades as servicio
from ..actividades import ReglaDeNegocio
from ..contexto import render_portal
from ..cumplimiento import (
    calcular_cargo, calcular_delegacion, calcular_funcionario, periodo_abierto, promedio, redondear, umbrales,
)
from ..models import Actividad
from ..pautas import PautaInvalida, guardar_pauta
from ..permisos import rol_requerido
from ..utilidades import entero


def _cargos(delegacion):
    """Cargos activos; primero los que tienen personal en la delegación."""
    cargos = list(Cargo.objects.filter(activo=True).order_by("id"))
    con_personal = set(
        get_user_model().objects.filter(rol=Rol.FUNCIONARIO, is_active=True, delegacion=delegacion)
        .values_list("cargo_id", flat=True)
    )
    return sorted(cargos, key=lambda c: (c.id not in con_personal, c.id))


def _cargo_elegido(request, cargos):
    pk = request.GET.get("cargo") or request.POST.get("cargo")
    elegido = next((c for c in cargos if str(c.pk) == str(pk)), None) if pk else None
    return elegido or (cargos[0] if cargos else None)


@rol_requerido(Rol.DELEGADO)
def dashboard(request):
    yo = request.user
    periodo = periodo_abierto()
    cargos = _cargos(yo.delegacion)
    cargo = _cargo_elegido(request, cargos)
    verde, ambar = umbrales()
    equipo = calcular_delegacion(yo.delegacion, periodo, cargo).get(cargo.id, []) if (periodo and cargo) else []
    por_validar = Actividad.objects.filter(
        funcionario__delegacion=yo.delegacion, activa=True, estado=Actividad.Estado.EN_REVISION
    ).count()
    return render_portal(request, "portal/dashboard.html", {
        "periodo": periodo, "cargos": cargos, "cargo": cargo,
        "equipo": [{"funcionario": r.funcionario, "pct": r.total_entero} for r in equipo],
        "pct": redondear(promedio(r.total for r in equipo)) if equipo else 0,
        "en_meta": sum(1 for r in equipo if r.total_entero >= verde),
        "en_riesgo": sum(1 for r in equipo if r.total_entero < ambar),
        "por_validar": por_validar,
    })


def _filas_borrador(post):
    return [
        {"nombre": n, "ponderador": p, "meta": m}
        for n, p, m in zip(post.getlist("nombre"), post.getlist("ponderador"), post.getlist("meta"))
    ]


@rol_requerido(Rol.DELEGADO)
def ponderaciones(request):
    yo = request.user
    periodo = periodo_abierto()
    cargos = _cargos(yo.delegacion)
    cargo = _cargo_elegido(request, cargos)
    borrador, editando = None, False

    if request.method == "POST" and cargo and periodo:
        borrador = _filas_borrador(request.POST)
        try:
            guardar_pauta(yo.delegacion, cargo, periodo, borrador)
        except PautaInvalida as exc:
            for error in exc.errores:
                messages.error(request, error)
            editando = True
        except ValidationError as exc:
            messages.error(request, " ".join(exc.messages))
            editando = True
        else:
            messages.success(request, "Pauta guardada correctamente.")
            borrador = None

    resultado = calcular_cargo(yo.delegacion, cargo, periodo) if (cargo and periodo) else None
    filas = []
    if resultado:
        filas = [
            {"nombre": f.item.nombre, "peso": int(f.peso), "meta": int(f.meta), "avance": f.avance,
             "cum": f.porcentaje_entero, "pond": f.ponderado}
            for f in resultado.filas
        ]
    filas_edicion = borrador if borrador is not None else [
        {"nombre": f["nombre"], "ponderador": f["peso"], "meta": f["meta"]} for f in filas
    ]
    return render_portal(request, "portal/ponderaciones.html", {
        "periodo": periodo, "cargos": cargos, "cargo": cargo, "filas": filas,
        "filas_edicion": filas_edicion, "editando": editando,
        "suma_pesos": int(resultado.suma_pesos) if resultado else 0,
        "total": resultado.total_entero if resultado else 0,
        "n_funcionarios": resultado.n_funcionarios if resultado else 0,
        "avances": {f["nombre"]: f["avance"] for f in filas},
    })


@rol_requerido(Rol.DELEGADO, Rol.COORDINADOR, Rol.ADMINISTRADOR)
def funcionario_detalle(request, pk):
    objetivo = get_object_or_404(
        get_user_model().objects.select_related("cargo", "delegacion"), pk=pk, rol=Rol.FUNCIONARIO
    )
    yo = request.user
    if yo.rol == Rol.DELEGADO and yo.delegacion_id != objetivo.delegacion_id:
        raise Http404()
    periodo = periodo_abierto()
    resultado = calcular_funcionario(objetivo, periodo)
    filas = [
        {"nombre": f.item.nombre, "peso": f.peso, "meta": f.meta, "avance": f.avance,
         "cum": f.porcentaje_entero, "pond": f.ponderado}
        for f in resultado.filas
    ]
    return render_portal(request, "portal/funcionario_detalle.html", {
        "objetivo": objetivo, "periodo": periodo, "filas": filas,
        "suma_pesos": resultado.suma_pesos, "total": resultado.total_entero,
    })


# --------------------------------------------------------------- Validación
@rol_requerido(Rol.DELEGADO)
def validacion(request):
    yo = request.user
    base = Actividad.objects.filter(funcionario__delegacion=yo.delegacion, activa=True).select_related("item", "funcionario")
    return render_portal(request, "portal/validacion.html", {
        "cola": base.filter(estado=Actividad.Estado.EN_REVISION).order_by("actualizada"),
        "historial": base.filter(verificada_en__isnull=False).order_by("-verificada_en")[:20],
    })


@rol_requerido(Rol.DELEGADO)
@require_POST
def validar(request, pk):
    actividad = get_object_or_404(Actividad.objects.select_related("funcionario"), pk=pk)
    aprobar = request.POST.get("accion") == "aprobar"
    try:
        servicio.revisar_actividad(request.user, actividad, aprobar, request.POST.get("motivo", "").strip())
    except ReglaDeNegocio as exc:
        messages.error(request, str(exc))
    else:
        messages.success(request, f"Actividad {actividad.codigo}: {'aprobada' if aprobar else 'rechazada'}.")
    return redirect("portal:validacion")
