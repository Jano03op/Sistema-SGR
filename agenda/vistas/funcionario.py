from datetime import date

from django.contrib import messages
from django.contrib.auth import get_user_model
from django.shortcuts import get_object_or_404, redirect
from django.utils import timezone
from django.views.decorators.http import require_POST

from actividades.models import Evidencia
from cuentas.validadores import Rol

from .. import actividades as servicio
from ..actividades import ReglaDeNegocio, VistaActividad
from ..contexto import render_agenda
from ..cumplimiento import calcular_funcionario, funcionarios_activos, periodo_abierto, snapshot_pauta
from ..models import ConfirmacionMetas
from ..permisos import rol_requerido
from ..utilidades import destino_seguro, entero, fecha_desde_texto, paginar

E = Evidencia.Estado


# ------------------------------------------------------------------- Mi perfil
@rol_requerido(Rol.FUNCIONARIO)
def perfil(request):
    yo = request.user
    periodo = periodo_abierto()
    resultado = calcular_funcionario(yo, periodo)
    filas = [
        {"nombre": f.item.nombre, "peso": f.peso, "meta": f.meta, "avance": f.avance,
         "falta": f.falta, "cum": f.porcentaje_entero}
        for f in resultado.filas
    ]
    propias = servicio._base().filter(funcionario=yo)
    conteos = {
        "total": propias.count(),
        "finalizadas": propias.filter(evidencia__estado=E.APROBADA).count(),
        "en_curso": propias.filter(servicio._filtro_estado(servicio.EN_CURSO) | servicio._filtro_estado(servicio.POR_HACER)).count(),
        "en_revision": propias.filter(evidencia__estado=E.PENDIENTE).count(),
    }
    proximas = servicio.vistas(propias.exclude(evidencia__estado=E.APROBADA).order_by("fecha", "pk")[:4])

    compromiso, desactualizado = None, False
    if periodo and yo.delegacion_id and yo.cargo_id:
        compromiso = ConfirmacionMetas.objects.filter(funcionario=yo, periodo=periodo).first()
        if compromiso:
            desactualizado = compromiso.pauta != snapshot_pauta(yo.delegacion, yo.cargo, periodo)
    jefe = get_user_model().objects.filter(rol=Rol.DELEGADO, is_active=True, delegacion=yo.delegacion_id).first()

    return render_agenda(request, "agenda/perfil.html", {
        "periodo": periodo, "filas": filas, "total": resultado.total_entero, "conteos": conteos,
        "proximas": proximas, "jefe": jefe, "compromiso": compromiso, "desactualizado": desactualizado,
        "tiene_pauta": bool(filas),
    })


@rol_requerido(Rol.FUNCIONARIO)
@require_POST
def compromiso_confirmar(request):
    yo = request.user
    periodo = periodo_abierto()
    pauta = snapshot_pauta(yo.delegacion, yo.cargo, periodo)
    if periodo is None or not pauta:
        messages.error(request, "Tu cargo aún no tiene una pauta definida para el período abierto.")
        return redirect("agenda:perfil")
    ConfirmacionMetas.objects.update_or_create(
        funcionario=yo, periodo=periodo, defaults={"pauta": pauta, "confirmado_en": timezone.now()}
    )
    messages.success(request, "Compromiso confirmado.")
    return redirect("agenda:perfil")


# ---------------------------------------------------------- Mis actividades
@rol_requerido(Rol.FUNCIONARIO, Rol.DELEGADO)
def actividades(request):
    yo = request.user
    partes = [yo.delegacion.nombre if yo.delegacion_id else "", yo.cargo.nombre if yo.cargo_id else yo.rol]
    pagina = paginar(request, servicio.actividades_de_qs(yo))
    return render_agenda(request, "agenda/mis_actividades.html", {
        "actividades": servicio.vistas(pagina.object_list, servicio.numeros_descendentes(pagina)),
        "pagina": pagina,
        "subtitulo": " · ".join(p for p in partes if p),
    })


def _leer_formulario(request, existente=None):
    yo = request.user
    post = request.POST
    errores = {}
    datos = {
        "fecha_texto": post.get("fecha", ""),
        "actividad": post.get("actividad", "").strip(),
        "accion": post.get("accion", "").strip(),
        "contacto": post.get("contacto", "").strip(),
        "fono": post.get("fono", "").strip(),
        "item_id": post.get("item", ""),
        "tubo": post.get("tubo") == "1",
        "cargo_id": post.get("cargo", ""),
        "funcionario_id": post.get("funcionario", ""),
    }
    datos["fecha"] = fecha_desde_texto(datos["fecha_texto"])
    if datos["fecha"] is None:
        errores["fecha"] = "Campo obligatorio"
    if not datos["actividad"]:
        errores["actividad"] = "Campo obligatorio"
    if not datos["accion"]:
        errores["accion"] = "Campo obligatorio"

    datos["asignado"] = None
    asignatario = yo
    if yo.rol == Rol.DELEGADO and existente is None:
        if not datos["cargo_id"]:
            errores["cargo"] = "Seleccione un cargo"
        elif not datos["funcionario_id"]:
            errores["funcionario"] = "Seleccione un funcionario"
        else:
            datos["asignado"] = funcionarios_activos(yo.delegacion).filter(
                pk=entero(datos["funcionario_id"]), cargo_id=entero(datos["cargo_id"])
            ).first()
            if datos["asignado"] is None:
                errores["funcionario"] = "Seleccione un funcionario de su delegación"
            else:
                asignatario = datos["asignado"]
    datos["item"] = None
    if "funcionario" not in errores and "cargo" not in errores:
        datos["item"] = servicio.items_de(asignatario).filter(pk=entero(datos["item_id"])).first()
    if datos["item"] is None:
        errores["item"] = "Seleccione un ítem"
    return datos, errores


def _contexto_formulario(request, existente, datos=None, errores=None):
    yo = request.user
    contexto = {
        "editando": existente is not None,
        "actividad": existente,
        "codigo": existente.codigo if existente else "Se genera al guardar",
        "valores": datos or {
            "fecha_texto": (existente.fecha if existente else date.today()).isoformat(),
            "actividad": existente.actividad if existente else "",
            "accion": existente.accion if existente else "",
            "contacto": existente.contacto if existente else "",
            "fono": existente.fono if existente else "",
            "item_id": str(existente.item_id) if existente else "",
            "tubo": existente.ingreso_al_tubo if existente else False,
            "cargo_id": "", "funcionario_id": "",
        },
        "errores": errores or {},
        "es_delegado": yo.rol == Rol.DELEGADO and existente is None,
    }
    if contexto["es_delegado"]:
        equipo = list(funcionarios_activos(yo.delegacion)) if yo.delegacion_id else []
        from indicadores.models import Item

        items = Item.objects.filter(activo=True, delegacion_id=yo.delegacion_id).order_by("nombre")
        contexto.update({
            "equipo": equipo,
            "cargos": sorted({(u.cargo_id, u.cargo.nombre) for u in equipo if u.cargo_id}),
            "items_por_cargo": [(i.pk, i.nombre, i.cargo_id) for i in items],
        })
    else:
        contexto["items"] = servicio.items_de(yo)
    return contexto


def _errores_de(errores, exc):
    if exc.campos:
        errores.update(exc.campos)
    else:
        errores["general"] = str(exc)


@rol_requerido(Rol.FUNCIONARIO, Rol.DELEGADO)
def actividad_nueva(request):
    if request.method == "POST":
        datos, errores = _leer_formulario(request)
        if not errores:
            try:
                servicio.crear_actividad(request.user, datos, asignado=datos["asignado"])
            except ReglaDeNegocio as exc:
                _errores_de(errores, exc)
            else:
                messages.success(request, "Actividad creada correctamente.")
                return redirect("agenda:actividades")
        return render_agenda(request, "agenda/nueva_actividad.html", _contexto_formulario(request, None, datos, errores))
    return render_agenda(request, "agenda/nueva_actividad.html", _contexto_formulario(request, None))


def _propia(request, pk):
    return get_object_or_404(servicio._base(), pk=pk, funcionario=request.user)


@rol_requerido(Rol.FUNCIONARIO, Rol.DELEGADO)
def actividad_editar(request, pk):
    modelo = _propia(request, pk)
    vista = VistaActividad(modelo)
    if not vista.editable:
        messages.error(request, "La actividad está en revisión o ya fue aprobada: es de solo lectura.")
        return redirect("agenda:actividades")
    if request.method == "POST":
        datos, errores = _leer_formulario(request, existente=vista)
        if not errores:
            try:
                servicio.editar_actividad(request.user, modelo, datos)
            except ReglaDeNegocio as exc:
                _errores_de(errores, exc)
            else:
                messages.success(request, "Cambios guardados.")
                return redirect("agenda:actividades")
        return render_agenda(request, "agenda/nueva_actividad.html", _contexto_formulario(request, vista, datos, errores))
    return render_agenda(request, "agenda/nueva_actividad.html", _contexto_formulario(request, vista))


def _accion(request, pk, accion, mensaje_ok):
    actividad = get_object_or_404(servicio._base(), pk=pk)
    try:
        accion(request.user, actividad)
    except ReglaDeNegocio as exc:
        messages.error(request, str(exc))
    else:
        messages.success(request, mensaje_ok)
    return redirect(destino_seguro(request, "agenda:actividades"))


@rol_requerido(Rol.FUNCIONARIO, Rol.DELEGADO)
@require_POST
def actividad_tubo(request, pk):
    return _accion(request, pk, servicio.alternar_tubo, "Se actualizó el ingreso al tubo.")


@rol_requerido(Rol.FUNCIONARIO, Rol.DELEGADO)
@require_POST
def actividad_desactivar(request, pk):
    return _accion(request, pk, servicio.desactivar_actividad, "Actividad desactivada.")


@rol_requerido(Rol.FUNCIONARIO, Rol.DELEGADO)
@require_POST
def actividad_evidencia(request, pk):
    actividad = get_object_or_404(servicio._base(), pk=pk)
    try:
        servicio.subir_evidencia(request.user, actividad, request.FILES.get("archivo"), request.POST.get("observacion", ""))
    except ReglaDeNegocio as exc:
        messages.error(request, str(exc))
    else:
        messages.success(request, "Evidencia guardada.")
    return redirect("agenda:actividades")
