from django.contrib import messages
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.views.decorators.http import require_POST

from cuentas.validadores import Rol
from indicadores.models import Periodo
from organizacion.models import Cargo, Delegacion

from ..contexto import render_portal
from ..models import ParametroSistema
from ..permisos import rol_requerido
from ..utilidades import entero, fecha_desde_texto

ADMIN = (Rol.ADMINISTRADOR,)


@rol_requerido(*ADMIN)
def panel_admin(request):
    return render_portal(request, "portal/panel_admin.html", {
        "umbral": ParametroSistema.entero("umbral_referencia", 80),
        "periodo_abierto": Periodo.objects.filter(abierto=True).first(),
        "delegaciones_activas": Delegacion.objects.filter(activa=True).count(),
        "cargos_activos": Cargo.objects.filter(activo=True).count(),
        "usuarios_activos": get_user_model().objects.filter(is_active=True).count(),
        "periodos": Periodo.objects.order_by("-fecha_inicio"),
    })


def _volver(area):
    return redirect(f"{reverse('portal:panel_admin')}?area={area}")


@rol_requerido(*ADMIN)
@require_POST
def periodos(request):
    accion = request.POST.get("accion")
    try:
        if accion == "crear":
            inicio = fecha_desde_texto(request.POST.get("inicio"))
            fin = fecha_desde_texto(request.POST.get("fin"))
            nombre = (request.POST.get("nombre") or "").strip()
            if not (inicio and fin and nombre):
                raise ValidationError("Indica nombre, fecha de inicio y fecha de término.")
            periodo = Periodo(nombre=nombre[:60], fecha_inicio=inicio, fecha_fin=fin, abierto=False)
            periodo.full_clean()
            periodo.save()
            messages.success(request, f"Período «{periodo.nombre}» creado.")
        elif accion in ("abrir", "cerrar"):
            periodo = get_object_or_404(Periodo, pk=entero(request.POST.get("id")))
            periodo.abierto = accion == "abrir"
            periodo.full_clean()
            periodo.save()
            messages.success(request, f"Período «{periodo.nombre}»: {'abierto' if periodo.abierto else 'cerrado'}.")
    except ValidationError as exc:
        for mensaje in exc.messages:
            messages.error(request, mensaje)
    return _volver("periodos")


@rol_requerido(*ADMIN)
@require_POST
def parametros(request):
    valor = entero(request.POST.get("umbral_referencia"), None)
    if valor is None or not (50 <= valor <= 100):
        messages.error(request, "El porcentaje de referencia debe estar entre 50 y 100.")
    else:
        ParametroSistema.objects.update_or_create(
            clave="umbral_referencia",
            defaults={"valor": str(valor), "descripcion": ParametroSistema.VALORES["umbral_referencia"][1]},
        )
        messages.success(request, "Parámetros guardados.")
    return _volver("params")
