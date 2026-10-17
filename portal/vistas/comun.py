from django.http import FileResponse, Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect
from django.views.decorators.http import require_POST

from cuentas.validadores import Rol

from .. import actividades as servicio
from ..avisos import marcar_leido
from ..contexto import render_portal
from ..models import Actividad
from ..permisos import INICIO_POR_ROL, rol_requerido


@rol_requerido()
def inicio(request):
    return redirect(INICIO_POR_ROL[request.user.rol])


@rol_requerido()
@require_POST
def aviso_leer(request, pk):
    marcar_leido(request.user, pk)
    return JsonResponse({"ok": True})


@rol_requerido()
def evidencia(request, pk):
    """Entrega la imagen solo a quien puede verla (dueño, tubo, su Delegado, Coordinador/Administrador)."""
    actividad = get_object_or_404(Actividad.objects.select_related("funcionario"), pk=pk)
    usuario = request.user
    permitido = (
        actividad.funcionario_id == usuario.id
        or actividad.ingreso_al_tubo
        or usuario.rol in (Rol.ADMINISTRADOR, Rol.COORDINADOR)
        or (usuario.rol == Rol.DELEGADO and usuario.delegacion_id == actividad.funcionario.delegacion_id)
    )
    if not permitido or not actividad.evidencia:
        raise Http404()
    return FileResponse(actividad.evidencia.open("rb"))


@rol_requerido()
def tubo(request):
    from django.contrib.auth import get_user_model

    item = request.GET.get("item") or None  # nombre del ítem
    estado = request.GET.get("estado") or None
    funcionario = request.GET.get("funcionario") or None
    from indicadores.models import Item

    en_tubo = Actividad.objects.filter(ingreso_al_tubo=True, activa=True)
    return render_portal(request, "portal/el_tubo.html", {
        "actividades": servicio.actividades_del_tubo(item, estado, funcionario),
        "nombres_items": sorted(set(Item.objects.filter(actividades_portal__in=en_tubo).values_list("nombre", flat=True))),
        "estados": [e.value for e in Actividad.Estado],
        "funcionarios": get_user_model().objects.filter(actividades_portal__in=en_tubo).distinct().order_by("first_name", "last_name"),
        "f_item": item or "", "f_estado": estado or "", "f_funcionario": funcionario or "",
    })
