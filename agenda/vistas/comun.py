from django.contrib.auth import get_user_model
from django.http import FileResponse, Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect
from django.views.decorators.http import require_POST

from actividades.models import Actividad
from cuentas.validadores import Rol

from .. import actividades as servicio
from ..avisos import marcar_leido
from ..contexto import render_agenda
from ..permisos import INICIO_POR_ROL, rol_requerido
from ..utilidades import paginar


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
    ev = servicio._evidencia(actividad)
    usuario = request.user
    permitido = (
        actividad.funcionario_id == usuario.id
        or actividad.ingresa_agenda
        or usuario.rol in (Rol.ADMINISTRADOR, Rol.COORDINADOR)
        or (usuario.rol == Rol.DELEGADO and usuario.delegacion_id == actividad.funcionario.delegacion_id)
    )
    if ev is None or not ev.archivo or not permitido:
        raise Http404()
    return FileResponse(ev.archivo.open("rb"))


@rol_requerido()
def tubo(request):
    item = request.GET.get("item") or None  # nombre del ítem
    estado = request.GET.get("estado") or None
    funcionario = request.GET.get("funcionario") or None
    en_tubo = servicio.tubo_base()
    pagina = paginar(request, servicio.tubo_qs(item, estado, funcionario))
    return render_agenda(request, "agenda/el_tubo.html", {
        "actividades": servicio.vistas(pagina.object_list),
        "pagina": pagina,
        "nombres_items": sorted(set(en_tubo.values_list("item__nombre", flat=True))),
        "estados": servicio.ESTADOS,
        "funcionarios": get_user_model().objects.filter(actividades__in=en_tubo).distinct().order_by("first_name", "last_name"),
        "f_item": item or "", "f_estado": estado or "", "f_funcionario": funcionario or "",
    })
