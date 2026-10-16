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