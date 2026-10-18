from django.contrib.auth import get_user_model
from django.shortcuts import get_object_or_404

from cuentas.validadores import Rol
from organizacion.models import Cargo, Delegacion

from ..contexto import render_agenda
from ..cumplimiento import (
    calcular_delegacion, funcionarios_activos, periodo_abierto, promedio, redondear, total_delegacion,
)
from ..permisos import rol_requerido

CONSULTA = (Rol.COORDINADOR, Rol.ADMINISTRADOR)

COLORES = ["c1", "c2", "c3", "c4", "c5", "c6"]


def _delegado_de(delegacion):
    return get_user_model().objects.filter(rol=Rol.DELEGADO, is_active=True, delegacion=delegacion).order_by("id").first()


@rol_requerido(*CONSULTA)
def delegaciones(request):
    periodo = periodo_abierto()
    tarjetas, total_funcionarios = [], 0
    for i, d in enumerate(Delegacion.objects.order_by("id")):
        resultados = calcular_delegacion(d, periodo) if periodo else {}
        n = funcionarios_activos(d).count()
        total_funcionarios += n
        delegado = _delegado_de(d)
        tarjetas.append({
            "delegacion": d, "n": n, "delegado": delegado, "color": COLORES[i % len(COLORES)],
            "pct": redondear(total_delegacion(resultados)) if resultados else 0,
        })
    return render_agenda(request, "agenda/delegaciones.html", {
        "tarjetas": tarjetas, "total": len(tarjetas),
        "activas": sum(1 for t in tarjetas if t["delegacion"].activa),
        "total_funcionarios": total_funcionarios, "periodo": periodo,
    })


@rol_requerido(*CONSULTA)
def delegacion_detalle(request, pk):
    d = get_object_or_404(Delegacion, pk=pk)
    periodo = periodo_abierto()
    resultados = calcular_delegacion(d, periodo) if periodo else {}
    grupos = []
    for cargo in Cargo.objects.filter(activo=True).order_by("id"):
        miembros = resultados.get(cargo.id, [])
        if not miembros:
            continue
        grupos.append({
            "cargo": cargo,
            "miembros": [{"funcionario": r.funcionario, "pct": r.total_entero} for r in miembros],
            "pct": redondear(promedio(r.total for r in miembros)),
        })
    return render_agenda(request, "agenda/delegacion_detalle.html", {
        "delegacion": d, "delegado": _delegado_de(d), "grupos": grupos,
        "pct": redondear(total_delegacion(resultados)) if resultados else 0,
        "n_funcionarios": sum(len(g["miembros"]) for g in grupos),
    })
