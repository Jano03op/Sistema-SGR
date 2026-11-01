"""Vistas de Actividades."""

from django.contrib import messages
from django.core.paginator import Paginator
from django.core.exceptions import ValidationError
import sqlite3

from django.db import IntegrityError, OperationalError, connection
from django.http import FileResponse, Http404, HttpResponseBadRequest
from django.core.files.storage import default_storage
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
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


def _denegar_sesion_invalida(vista):
    from functools import wraps
    from django.contrib.auth import SESSION_KEY
    from django.http import HttpResponseForbidden
    from cuentas.views import limpiar_sesion_invalida

    @wraps(vista)
    def protegida(request, *args, **kwargs):
        if not request.user.is_authenticated and SESSION_KEY in request.session:
            return limpiar_sesion_invalida(lambda req: HttpResponseForbidden('La sesión no está activa.'))(request)
        return vista(request, *args, **kwargs)
    return protegida


@_denegar_sesion_invalida
@exigir_roles(Rol.DELEGADO)
@require_http_methods(['GET', 'POST'])
def solicitar_correccion(request, pk):
    from .servicios import solicitar_correccion as solicitar
    actividad = get_object_or_404(Actividad.objects.select_related('funcionario', 'evidencia'),
        pk=pk, funcionario__delegacion_id=request.user.delegacion_id)
    contexto = {'actividad': actividad}
    if request.method == 'POST':
        motivo = request.POST.get('motivo', '').strip()
        try:
            revision = int(request.POST.get('revision', ''))
        except ValueError:
            return HttpResponseBadRequest('Revisión inválida.')
        if not motivo or revision < 1:
            return HttpResponseBadRequest('El motivo y la revisión son obligatorios.')
        try:
            solicitar(request.user, pk, revision=revision, motivo=motivo)
        except OperationalError as error:
            codigo = getattr(error.__cause__, 'sqlite_errorcode', None)
            if connection.vendor != 'sqlite' or codigo is None or (codigo & 0xff) not in (sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED):
                raise
            contexto['error'] = 'La actividad cambió. Recargue antes de reintentar.'
            return render(request, 'actividades/solicitar_correccion.html', contexto, status=409)
        except ValidationError as error:
            contexto['error'] = ' '.join(error.messages)
            return render(request, 'actividades/solicitar_correccion.html', contexto, status=409)
        messages.success(request, 'Corrección solicitada. El puntaje queda suspendido.')
        return redirect('actividades:historial_actividad', pk=pk)
    return render(request, 'actividades/solicitar_correccion.html', contexto)


@exigir_roles(Rol.FUNCIONARIO, Rol.DELEGADO)
@require_http_methods(['GET'])
def foto_correccion(request, pk):
    from .models import CorreccionActividad
    correccion = get_object_or_404(CorreccionActividad.objects.select_related('actividad__funcionario'), pk=pk)
    actividad = correccion.actividad
    if ((request.user.rol == Rol.FUNCIONARIO and actividad.funcionario_id != request.user.pk) or
            (request.user.rol == Rol.DELEGADO and actividad.funcionario.delegacion_id != request.user.delegacion_id)):
        raise Http404
    return FileResponse(default_storage.open(correccion.foto_original, 'rb'))


@exigir_roles(Rol.FUNCIONARIO, Rol.DELEGADO)
@require_http_methods(['GET'])
def foto_version_correccion(request, pk):
    from .models import VersionCorreccion
    version = get_object_or_404(VersionCorreccion.objects.select_related('correccion__actividad__funcionario'), pk=pk)
    actividad = version.correccion.actividad
    if ((request.user.rol == Rol.FUNCIONARIO and actividad.funcionario_id != request.user.pk) or
            (request.user.rol == Rol.DELEGADO and actividad.funcionario.delegacion_id != request.user.delegacion_id)):
        raise Http404
    return FileResponse(default_storage.open(version.foto, 'rb'))


@_denegar_sesion_invalida
@exigir_roles(Rol.FUNCIONARIO)
@require_http_methods(['GET', 'POST'])
def reenviar_correccion(request, pk):
    from .formularios import FormularioCorreccionSolicitada
    from .servicios import reenviar_correccion as reenviar
    actividad = get_object_or_404(Actividad.objects.select_related('evidencia'), pk=pk, funcionario=request.user)
    if request.method == 'POST' and any(k in request.POST or k in request.FILES for k in ('fecha', 'item', 'funcionario', 'codigo')):
        return HttpResponseBadRequest('No se pueden modificar fecha, ítem, responsable ni código.')
    form = FormularioCorreccionSolicitada(request.POST if request.method == 'POST' else None,
        request.FILES or None, instance=actividad, initial={'revision': actividad.revision_puntaje})
    contexto = {'form': form, 'actividad': actividad}
    if request.method == 'POST':
        from indicadores.models import Periodo
        if not Periodo.objects.filter(abierto=True, fecha_inicio__lte=actividad.fecha, fecha_fin__gte=actividad.fecha).exists():
            form.add_error(None, 'El período de esta actividad está cerrado.')
            return render(request, 'actividades/reenviar_correccion.html', contexto, status=409)
        if not form.is_valid():
            return render(request, 'actividades/reenviar_correccion.html', contexto, status=400)
        try:
            reenviar(request.user, pk, revision=form.cleaned_data['revision'], datos=form.cleaned_data,
                     foto=form.cleaned_data.get('foto'))
        except ValidationError as error:
            form.add_error(None, ' '.join(error.messages))
            return render(request, 'actividades/reenviar_correccion.html', contexto, status=409)
        except OperationalError as error:
            codigo = getattr(error.__cause__, 'sqlite_errorcode', None)
            if connection.vendor != 'sqlite' or codigo is None or (codigo & 0xff) not in (sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED):
                raise
            form.add_error(None, 'La corrección cambió. Recargue antes de reintentar.')
            return render(request, 'actividades/reenviar_correccion.html', contexto, status=409)
        messages.success(request, 'Corrección enviada para nueva revisión.')
        return redirect('actividades:mis_actividades')
    return render(request, 'actividades/reenviar_correccion.html', contexto)


# ---------------------------------------------------------------- Funcionario

@exigir_roles(Rol.FUNCIONARIO)
def mis_actividades(request):
    actividades = (
        Actividad.objects.filter(funcionario=request.user)
        .select_related("item", "evidencia").prefetch_related('correcciones')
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
    if evidencia.actividad.correccion_activa:
        return render(request, 'actividades/corregir_evidencia.html',
                      {'form': FormularioCorregir(), 'evidencia': evidencia, 'error': 'Use la corrección solicitada.'}, status=409)
    if request.method == "POST":
        form = FormularioCorregir(request.POST, request.FILES)
        if form.is_valid():
            try:
                evidencia.corregir(request.user, form.cleaned_data["foto"])
            except OperationalError as error:
                codigo = getattr(error.__cause__, 'sqlite_errorcode', None)
                if connection.vendor != 'sqlite' or codigo is None or (codigo & 0xff) not in (sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED):
                    raise
                form.add_error(None, 'La evidencia cambió. Recargue antes de reintentar.')
                return render(request, 'actividades/corregir_evidencia.html', {'form': form, 'evidencia': evidencia}, status=409)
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
    from django.db.models import Exists, OuterRef
    from indicadores.models import Periodo
    periodos_evidencia = Periodo.objects.filter(abierto=True,
        fecha_inicio__lte=OuterRef('actividad__fecha'), fecha_fin__gte=OuterRef('actividad__fecha'))
    pendientes = (
        _evidencias_de_mi_delegacion(request)
        .annotate(periodo_abierto=Exists(periodos_evidencia))
        .filter(estado=Evidencia.Estado.PENDIENTE)
        .order_by("subida_en", "pk")
    )
    pagina = _pagina(request, pendientes)
    from .forms import RevisionPuntaje
    from .selectores_mesa import pendientes_delegado
    revisiones, alertas, cantidad = pendientes_delegado(request.user)
    seleccion = request.GET.get('actividad')
    actividad = None
    form = None
    correccion = None
    abierto = False
    if seleccion is not None:
        if not seleccion.isascii() or not seleccion.isdecimal() or len(seleccion) > 18:
            raise Http404
        actividad = get_object_or_404(Actividad.objects.select_related('funcionario', 'item', 'evidencia'),
            pk=int(seleccion), funcionario__delegacion_id=request.user.delegacion_id)
        correccion = actividad.correccion_activa
        abierto = Periodo.objects.filter(abierto=True, fecha_inicio__lte=actividad.fecha, fecha_fin__gte=actividad.fecha).exists()
        evidencia = getattr(actividad, 'evidencia', None)
        if abierto and evidencia and evidencia.estado == Evidencia.Estado.APROBADA and actividad.puntuar is None and not (correccion and correccion.estado in ('solicitada', 'enviada')):
            form = RevisionPuntaje(initial={'revision': actividad.revision_puntaje, 'tipo': actividad.tipo_declarado, 'beneficiario': actividad.beneficiario_declarado})
    periodos_actividad = Periodo.objects.filter(abierto=True,
        fecha_inicio__lte=OuterRef('fecha'), fecha_fin__gte=OuterRef('fecha'))
    por_puntaje = Actividad.objects.annotate(periodo_abierto=Exists(periodos_actividad)).filter(
        funcionario__delegacion_id=request.user.delegacion_id,
        evidencia__estado=Evidencia.Estado.APROBADA, puntuar__isnull=True
    ).exclude(correcciones__estado__in=('solicitada', 'enviada')).select_related('funcionario', 'item').order_by('-fecha', '-pk')
    return render(
        request, "actividades/cola_validacion.html", {"evidencias": pagina, "pagina": pagina,
                                                       "por_puntaje": por_puntaje, "revisiones": revisiones,
                                                       "alertas": alertas, "actividad": actividad,
                                                       "correccion": correccion, "abierto": abierto, "form": form})


@exigir_roles(Rol.DELEGADO)
@require_http_methods(["GET", "POST"])
def revisar_puntaje(request, pk):
    from .forms import RevisionPuntaje

    actividad = get_object_or_404(Actividad.objects.select_related('funcionario', 'evidencia'),
        pk=pk, funcionario__delegacion_id=request.user.delegacion_id)
    if not hasattr(actividad, 'evidencia') or actividad.evidencia.estado != Evidencia.Estado.APROBADA:
        if request.method == 'POST' and actividad.correccion_activa:
            from django.http import HttpResponse
            return HttpResponse('La corrección está pendiente.', status=409)
        raise Http404

    form = RevisionPuntaje(request.POST or None, initial={'revision': actividad.revision_puntaje,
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
        if request.POST.get('mesa') == '1':
            return redirect(f"{reverse('actividades:cola_validacion')}?actividad={actividad.pk}")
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
        token = request.POST.get('revision')
        try:
            revision = int(token) if token else None
        except ValueError:
            return HttpResponseBadRequest('Revisión inválida.')
        if accion == "aprobar":
            evidencia.aprobar(request.user, revision=revision)
        else:
            evidencia.rechazar(request.user, observacion, revision=revision)
    except OperationalError as error:
        codigo = getattr(error.__cause__, 'sqlite_errorcode', None)
        if connection.vendor != 'sqlite' or codigo is None or (codigo & 0xff) not in (sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED):
            raise
        contexto['error'] = 'La evidencia cambió. Recargue antes de reintentar.'
        return render(request, plantilla, contexto, status=409)
    except ValidationError as error:
        # Por ejemplo, la evidencia ya fue resuelta: conflicto (409).
        evidencia.refresh_from_db()
        contexto["error"] = " ".join(error.messages)
        return render(request, plantilla, contexto, status=409)

    messages.success(request, "Evidencia aprobada." if accion == "aprobar" else "Evidencia rechazada.")
    if request.POST.get('mesa') == '1':
        return redirect(f"{reverse('actividades:cola_validacion')}?actividad={evidencia.actividad_id}")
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
