"""Vistas de Actividades."""

from django.contrib import messages
from django.core.paginator import Paginator
from django.core.exceptions import ValidationError
from django.db import IntegrityError, OperationalError, transaction
from django.http import FileResponse, Http404, HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods

from cuentas.validadores import Rol

from .formularios import FormularioActividad, FormularioCorregir
from .models import Actividad, Evidencia, Validacion
from .permisos import exigir_roles


@exigir_roles(Rol.DELEGADO)
@require_http_methods(["GET", "POST"])
def asignar(request):
    from .formularios import FormularioAsignacion
    from .servicios import asignar_actividad

    form = FormularioAsignacion(
        request.POST if request.method == "POST" else None, delegado=request.user)
    if request.method == "POST" and form.is_valid():
        try:
            actividad = asignar_actividad(request.user, form.save(commit=False))
        except ValidationError as error:
            form.add_error(None, " ".join(error.messages))
        else:
            messages.success(request, f"Actividad {actividad.codigo} asignada.")
            return redirect("actividades:asignar")
    return render(request, "actividades/asignar.html", {"form": form})


@exigir_roles(Rol.FUNCIONARIO)
@require_http_methods(["GET", "POST"])
def entregar(request, pk):
    from .formularios import FormularioEntrega
    from .servicios import entregar_evidencia

    actividad = get_object_or_404(
        Actividad, pk=pk, funcionario=request.user,
        asignada_por__isnull=False, evidencia__isnull=True)
    form = FormularioEntrega(
        request.POST if request.method == "POST" else None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        try:
            entregar_evidencia(request.user, actividad, form.cleaned_data["foto"])
        except (IntegrityError, OperationalError) as error:
            if isinstance(error, OperationalError) and not any(
                    marca in str(error).lower()
                    for marca in ("locked", "deadlock", "serialization")):
                raise
            form.add_error(None, "La entrega cambió. Recargue antes de reintentar.")
            return render(request, "actividades/entregar.html", {
                "form": form, "actividad": actividad}, status=409)
        except ValidationError as error:
            form.add_error(None, " ".join(error.messages))
            if Evidencia.objects.filter(actividad=actividad).exists():
                return render(request, "actividades/entregar.html", {
                    "form": form, "actividad": actividad}, status=409)
        else:
            messages.success(request, "Evidencia enviada para revisión.")
            return redirect("actividades:mis_actividades")
    return render(request, "actividades/entregar.html", {
        "form": form, "actividad": actividad})


def _pagina(request, consulta, parametro="pagina", por_pagina=20):
    """Página pedida en la URL; un número inválido muestra la primera o la última."""
    return Paginator(consulta, por_pagina).get_page(request.GET.get(parametro))


# ---------------------------------------------------------------- Funcionario

@exigir_roles(Rol.FUNCIONARIO)
def mis_actividades(request):
    actividades = (
        Actividad.objects.filter(funcionario=request.user)
        .select_related("item", "evidencia")
        .order_by("-fecha", "-pk")
    )
    pagina = _pagina(request, actividades)
    return render(
        request, "actividades/mis_actividades.html", {"actividades": pagina, "pagina": pagina})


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
            try:
                evidencia.corregir(request.user, form.cleaned_data["foto"])
            except ValidationError as error:
                evidencia.refresh_from_db()
                form.add_error(None, " ".join(error.messages))
                return render(
                    request, "actividades/corregir_evidencia.html",
                    {"form": form, "evidencia": evidencia}, status=409)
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
        .order_by("subida_en", "pk")
    )
    pagina = _pagina(request, pendientes)
    return render(
        request, "actividades/cola_validacion.html", {"evidencias": pagina, "pagina": pagina})


@exigir_roles(Rol.DELEGADO)
@require_http_methods(["GET", "POST"])
def validar(request, pk):
    # Una evidencia de otra delegación no existe para este delegado: 404.
    evidencia = get_object_or_404(_evidencias_de_mi_delegacion(request), pk=pk)
    plantilla = "actividades/validar_evidencia.html"
    contexto = {"evidencia": evidencia, "error": None}

    if request.method == "GET":
        return render(request, plantilla, contexto)

    accion = request.POST.get("accion")
    observacion = request.POST.get("observacion", "")
    if accion not in ("aprobar", "rechazar"):
        return HttpResponseBadRequest("Acción desconocida.")
    if accion == "rechazar" and not observacion.strip():
        contexto["error"] = "El rechazo exige un motivo."
        return render(request, plantilla, contexto)  # se corrige en pantalla (200)

    try:
        if accion == "aprobar":
            evidencia.aprobar(request.user)
        else:
            evidencia.rechazar(request.user, observacion)
    except ValidationError as error:
        # Por ejemplo, la evidencia ya fue resuelta: conflicto (409).
        evidencia.refresh_from_db()
        contexto["error"] = " ".join(error.messages)
        return render(request, plantilla, contexto, status=409)

    messages.success(request, "Evidencia aprobada." if accion == "aprobar" else "Evidencia rechazada.")
    return redirect("actividades:cola_validacion")


@exigir_roles(Rol.DELEGADO)
def historial_validaciones(request):
    registros = (
        Validacion.objects.filter(
            evidencia__actividad__funcionario__delegacion_id=request.user.delegacion_id)
        .select_related(
            "evidencia__actividad__funcionario",
            "evidencia__actividad__item",
            "verificador")
        .order_by("-registrada_en", "-pk")
    )
    pagina = _pagina(request, registros)
    return render(
        request, "actividades/historial_validaciones.html", {"registros": pagina, "pagina": pagina})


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

# ------------------------------------------------------- Búsqueda por código

@exigir_roles(Rol.FUNCIONARIO, Rol.DELEGADO)
def buscar_codigo(request):
    """Busca una actividad por su código, solo dentro del alcance del usuario."""
    codigo = request.GET.get("codigo", "").strip().upper()
    actividad = None
    if codigo:
        actividades = Actividad.objects.select_related(
            "item", "funcionario", "evidencia")
        if request.user.rol == Rol.FUNCIONARIO:
            actividades = actividades.filter(funcionario=request.user)
        else:
            actividades = actividades.filter(
                funcionario__delegacion_id=request.user.delegacion_id)
        actividad = actividades.filter(codigo=codigo).first()
    return render(request, "actividades/buscar_codigo.html", {
        "codigo": codigo,
        "actividad": actividad,
        "es_delegado": request.user.rol == Rol.DELEGADO,
    })