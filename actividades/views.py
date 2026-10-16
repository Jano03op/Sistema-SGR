"""Vistas de Actividades."""

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db import transaction
from django.http import FileResponse, Http404, HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods

from cuentas.validadores import Rol

from .formularios import FormularioActividad, FormularioCorregir
from .models import Actividad, Evidencia, Validacion
from .permisos import exigir_roles


# ---------------------------------------------------------------- Funcionario

@exigir_roles(Rol.FUNCIONARIO)
def mis_actividades(request):
    actividades = (
        Actividad.objects.filter(funcionario=request.user)
        .select_related("item", "evidencia")
        .order_by("-fecha", "-pk")
    )
    return render(
        request, "actividades/mis_actividades.html", {"actividades": actividades})


@exigir_roles(Rol.FUNCIONARIO)
@require_http_methods(["GET", "POST"])
def registrar(request):
    if request.method == "POST":
        form = FormularioActividad(
            request.POST, request.FILES, funcionario=request.user)
        if form.is_valid():
            try:
                # Todo o nada: si falla la evidencia, no queda la actividad suelta.
                with transaction.atomic():
                    actividad = form.save()
                    Evidencia.objects.create(
                        actividad=actividad, archivo=form.cleaned_data["foto"])
            except ValidationError as error:
                form.add_error(None, " ".join(error.messages))
            else:
                messages.success(request, f"Actividad {actividad.codigo} registrada.")
                return redirect("actividades:mis_actividades")
    else:
        form = FormularioActividad(funcionario=request.user)
    return render(request, "actividades/actividad_form.html", {"form": form})


@exigir_roles(Rol.FUNCIONARIO)
@require_http_methods(["GET", "POST"])
def corregir(request, pk):
    # Solo existe para su dueño y solo si fue rechazada; en otro caso, 404.
    evidencia = get_object_or_404(
        Evidencia.objects.select_related("actividad"),
        pk=pk,
        actividad__funcionario=request.user,
        estado=Evidencia.Estado.RECHAZADA,
    )
    if request.method == "POST":
        form = FormularioCorregir(request.POST, request.FILES)
        if form.is_valid():
            evidencia.corregir(request.user, form.cleaned_data["foto"])
            messages.success(request, "Evidencia reenviada para revisión.")
            return redirect("actividades:mis_actividades")
    else:
        form = FormularioCorregir()
    return render(
        request, "actividades/corregir_evidencia.html",
        {"form": form, "evidencia": evidencia})



# ------------------------------------------------------------------- Delegado

def _evidencias_de_mi_delegacion(request):
    """Evidencias de los funcionarios de la delegación del usuario actual."""
    return Evidencia.objects.filter(
        actividad__funcionario__delegacion_id=request.user.delegacion_id
    ).select_related("actividad__funcionario", "actividad__item")


@exigir_roles(Rol.DELEGADO)
def cola_validacion(request):
    pendientes = (
        _evidencias_de_mi_delegacion(request)
        .filter(estado=Evidencia.Estado.PENDIENTE)
        .order_by("subida_en")
    )
    return render(
        request, "actividades/cola_validacion.html", {"evidencias": pendientes})


@exigir_roles(Rol.DELEGADO)
@require_http_methods(["GET", "POST"])
def validar(request, pk):
    # Una evidencia de otra delegación no existe para este delegado: 404.
    evidencia = get_object_or_404(_evidencias_de_mi_delegacion(request), pk=pk)
    contexto = {"evidencia": evidencia, "error": None}
    estado = 200
    if request.method == "POST":
        accion = request.POST.get("accion")
        try:
            if accion == "aprobar":
                evidencia.aprobar(request.user)
            elif accion == "rechazar":
                evidencia.rechazar(request.user, request.POST.get("observacion", ""))
            else:
                return HttpResponseBadRequest("Acción desconocida.")
        except ValidationError as error:
            contexto["error"] = " ".join(error.messages)
            # Falta el motivo: se corrige en pantalla (200). Ya resuelta: conflicto (409).
            estado = 200 if hasattr(error, "error_dict") else 409
            evidencia.refresh_from_db()
        else:
            messages.success(request, "Decisión registrada.")
            return redirect("actividades:cola_validacion")
    return render(
        request, "actividades/validar_evidencia.html", contexto, status=estado)


@exigir_roles(Rol.DELEGADO)
def historial_validaciones(request):
    registros = (
        Validacion.objects.filter(
            evidencia__actividad__funcionario__delegacion_id=request.user.delegacion_id)
        .select_related(
            "evidencia__actividad__funcionario",
            "evidencia__actividad__item",
            "verificador")
        .order_by("-fecha")
    )
    return render(
        request, "actividades/historial_validaciones.html", {"registros": registros})


# ------------------------------------------------------------- Foto protegida

@exigir_roles(Rol.FUNCIONARIO, Rol.DELEGADO)
def archivo_evidencia(request, pk):
    """Entrega la foto solo a su dueño o al delegado de la misma delegación."""
    evidencia = get_object_or_404(
        Evidencia.objects.select_related("actividad__funcionario"), pk=pk)
    actividad = evidencia.actividad
    if request.user.rol == Rol.FUNCIONARIO:
        permitido = actividad.funcionario_id == request.user.pk
    else:
        permitido = actividad.funcionario.delegacion_id == request.user.delegacion_id
    if not permitido:
        raise Http404
    return FileResponse(evidencia.archivo.open("rb"))