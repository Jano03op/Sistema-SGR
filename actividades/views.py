"""Vistas de Actividades."""

from django.contrib import messages
from django.core.paginator import Paginator
from django.core.exceptions import ValidationError
import sqlite3

from django.db import IntegrityError, OperationalError, connection
from django.http import FileResponse, Http404, HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods

from cuentas.validadores import Rol

from .formularios import FormularioCorregir
from .formularios_ingreso import FormularioIngreso
from .ingreso import guardar_ingreso
from .filtros_historial import FiltrosHistorialValidaciones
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
        evidencia__isnull=True)
    form = FormularioEntrega(
        request.POST if request.method == "POST" else None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        try:
            entregar_evidencia(request.user, actividad, form.cleaned_data["foto"],
                tipo_declarado=form.cleaned_data['tipo_declarado'],
                beneficiario_declarado=form.cleaned_data['beneficiario_declarado'])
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
    codigo = request.GET.get("codigo", "").strip().upper()
    if codigo:
        actividades = actividades.filter(codigo__icontains=codigo)
    pagina = _pagina(request, actividades)
    return render(
        request, "actividades/mis_actividades.html",
        {"actividades": pagina, "pagina": pagina, "codigo": codigo})


@exigir_roles(Rol.FUNCIONARIO)
@require_http_methods(["GET", "POST"])
def registrar(request):
    datos = request.POST.copy() if request.method == "POST" else None
    if datos is not None and "fecha" not in datos and "fecha_limite" in datos:
        # Compatibilidad del POST antiguo sin redirección que pierda el cuerpo.
        datos["fecha"] = datos["fecha_limite"]
    form = FormularioIngreso(datos, request.FILES or None, funcionario=request.user)
    if request.method == "POST" and form.is_valid():
        try:
            registro = guardar_ingreso(request.user, form)
        except ValidationError as error:
            form.add_error(None, " ".join(error.messages))
        else:
            if form.es_futura:
                messages.success(request, "Solicitud ingresada en el Tubo. Todavía no suma a las metas.")
                return redirect("actividades:solicitud_detalle", pk=registro.pk)
            messages.success(request, f"Actividad {registro.codigo} registrada.")
            return redirect("actividades:mis_actividades")
    return render(request, "actividades/actividad_form.html", {"form": form})


@exigir_roles(Rol.FUNCIONARIO)
@require_http_methods(["POST"])
def retirar_tubo(request, pk):
    from .retiro_tubo import retirar_del_tubo

    retirar_del_tubo(request.user, pk)
    messages.success(request, "Actividad retirada del listado del Tubo.")
    return redirect("agenda:tubo")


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
    por_puntaje = Actividad.objects.filter(
        funcionario__delegacion_id=request.user.delegacion_id,
        evidencia__estado=Evidencia.Estado.APROBADA, puntuar__isnull=True
    ).select_related('funcionario', 'item').order_by('-fecha', '-pk')
    return render(
        request, "actividades/cola_validacion.html", {"evidencias": pagina, "pagina": pagina,
                                                       "por_puntaje": por_puntaje})


@exigir_roles(Rol.DELEGADO)
@require_http_methods(["GET", "POST"])
def revisar_puntaje(request, pk):
    from django import forms

    actividad = get_object_or_404(Actividad.objects.select_related('funcionario', 'evidencia'),
        pk=pk, funcionario__delegacion_id=request.user.delegacion_id,
        evidencia__estado=Evidencia.Estado.APROBADA)

    class Revision(forms.Form):
        revision = forms.IntegerField(min_value=1, widget=forms.HiddenInput)
        tipo = forms.ChoiceField(label='Tipo confirmado', choices=[('', 'Seleccione')] + Actividad.TIPO_CHOICES[1:])
        beneficiario = forms.ChoiceField(label='Beneficiario confirmado', choices=[('', 'Seleccione')] + Actividad.BENEFICIARIO_CHOICES[1:])
        puntuar = forms.ChoiceField(label='Decisión de puntaje', choices=[('', 'Seleccione'), ('si', 'Sí'), ('no', 'No')])

    form = Revision(request.POST or None, initial={'revision': actividad.revision_puntaje,
        'tipo': actividad.tipo_declarado, 'beneficiario': actividad.beneficiario_declarado})
    if request.method == 'POST' and form.is_valid():
        try:
            actividad.revisar_puntaje(request.user, revision=form.cleaned_data['revision'],
                tipo=form.cleaned_data['tipo'], beneficiario=form.cleaned_data['beneficiario'],
                puntuar=form.cleaned_data['puntuar'] == 'si')
        except OperationalError as error:
            causa = error.__cause__
            codigo = getattr(causa, 'sqlite_errorcode', None)
            if connection.vendor != 'sqlite' or codigo is None or (codigo & 0xff) not in (sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED):
                raise
            form.add_error(None, 'La decisión cambió. Recargue antes de reintentar.')
            return render(request, 'actividades/revisar_puntaje.html', {'form': form, 'actividad': actividad}, status=409)
        except ValidationError as error:
            form.add_error(None, error)
            return render(request, 'actividades/revisar_puntaje.html', {'form': form, 'actividad': actividad}, status=409)
        messages.success(request, 'Decisión de puntaje registrada.')
        return redirect('actividades:cola_validacion')
    return render(request, 'actividades/revisar_puntaje.html', {'form': form, 'actividad': actividad})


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
    filtros = FiltrosHistorialValidaciones(request.GET, registros=registros)
    validos = filtros.is_valid()
    registros = filtros.aplicar(registros) if validos else registros.none()
    codigo = request.GET.get("codigo", "").strip().upper()
    if codigo:
        registros = registros.filter(evidencia__actividad__codigo__icontains=codigo)
    pagina = _pagina(request, registros)
    filtros_activos = any(request.GET.get(campo, "") for campo in filtros.fields)
    return render(
        request, "actividades/historial_validaciones.html",
        {"registros": pagina, "pagina": pagina, "codigo": codigo,
         "filtros": filtros, "filtros_activos": filtros_activos},
        status=200 if validos else 400)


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
