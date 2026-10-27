"""Pantallas de la agenda con el diseño de Figma: perfil, registro y asignación de actividades, Mis actividades,
El Tubo, tablero del Delegado, ponderaciones, validación y vistas del Coordinador y del Administrador.

El cálculo sale de `agenda.selectores` / `agenda.cumplimiento` (la misma fuente del equipo) y las operaciones
sobre actividades, de Actividades e Indicadores; aquí solo se presentan y se orquestan."""
from datetime import date, datetime

from django.contrib import messages
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.http import FileResponse, Http404, HttpResponseBadRequest, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from actividades.models import Actividad, Evidencia
from actividades.permisos import exigir_roles
from cuentas.validadores import Rol
from indicadores.models import Item, Periodo
from organizacion.models import Cargo, Delegacion
from .. import selectores
from ..cumplimiento import CERO, cumplimiento_item, promedio, redondear

from . import servicios
from .avisos import marcar_leido
from .contexto import render_agenda
from ..models import ConfirmacionMetas
from .pautas import PautaInvalida, guardar_pauta
from .servicios import ReglaDeNegocio, VistaActividad

POR_PAGINA = 20
E = Evidencia.Estado
INICIO_POR_ROL = {
    Rol.ADMINISTRADOR: "agenda:pantallas:panel_admin",
    Rol.COORDINADOR: "agenda:pantallas:delegaciones",
    Rol.DELEGADO: "agenda:pantallas:dashboard",
    Rol.FUNCIONARIO: "agenda:pantallas:perfil",
}
CONSULTA = (Rol.COORDINADOR, Rol.ADMINISTRADOR)
COLORES = ["c1", "c2", "c3", "c4", "c5", "c6"]


def _pagina(request, coleccion, param="pagina"):
    return Paginator(coleccion, POR_PAGINA).get_page(request.GET.get(param))


def _entero(valor, defecto=0):
    try:
        return int(str(valor).strip())
    except (TypeError, ValueError):
        return defecto


def _fecha(texto):
    try:
        return datetime.strptime((texto or "").strip(), "%Y-%m-%d").date()
    except ValueError:
        return None


def _destino_seguro(request, por_defecto):
    destino = request.POST.get("next") or request.GET.get("next") or ""
    if destino and url_has_allowed_host_and_scheme(
            destino, allowed_hosts={request.get_host()}, require_https=request.is_secure()):
        return destino
    return por_defecto


# ------------------------------------------------------------ inicio y avisos
@exigir_roles(*Rol.values)
def inicio(request):
    return redirect(INICIO_POR_ROL[request.user.rol])


@exigir_roles(*Rol.values)
@require_POST
def aviso_leer(request, pk):
    marcar_leido(request.user, pk)
    return JsonResponse({"ok": True})


# ------------------------------------------------------------------- Mi perfil
@exigir_roles(Rol.FUNCIONARIO)
@require_GET
def perfil(request):
    yo = request.user
    periodo = servicios.periodo_abierto()
    datos = selectores.perfil(yo, periodo)
    filas = [
        {"nombre": f.item.nombre, "peso": f.peso, "meta": f.meta, "avance": f.avance,
         "falta": f.falta, "cum": int(redondear(f.porcentaje))}
        for f in datos["filas"]
    ]
    propias = servicios._base().filter(funcionario=yo)
    conteos = {
        "total": propias.count(),
        "finalizadas": propias.filter(evidencia__estado=E.APROBADA).count(),
        "en_curso": propias.filter(servicios._filtro_estado(servicios.EN_CURSO) | servicios._filtro_estado(servicios.POR_HACER)).count(),
        "en_revision": propias.filter(evidencia__estado=E.PENDIENTE).count(),
    }
    proximas = servicios.vistas(propias.exclude(evidencia__estado=E.APROBADA).order_by("fecha", "pk")[:4])

    compromiso, desactualizado = None, False
    if periodo and yo.delegacion_id and yo.cargo_id:
        compromiso = ConfirmacionMetas.objects.filter(funcionario=yo, periodo=periodo).first()
        if compromiso:
            desactualizado = compromiso.pauta != servicios.snapshot_pauta(yo.delegacion, yo.cargo, periodo)
    jefe = get_user_model().objects.filter(rol=Rol.DELEGADO, is_active=True, delegacion=yo.delegacion_id).first()
    return render_agenda(request, "agenda/pantallas/perfil.html", {
        "periodo": periodo, "filas": filas, "total": int(redondear(datos["total"])), "conteos": conteos,
        "proximas": proximas, "jefe": jefe, "compromiso": compromiso, "desactualizado": desactualizado,
        "tiene_pauta": bool(filas),
    })


@exigir_roles(Rol.FUNCIONARIO)
@require_POST
def compromiso_confirmar(request):
    yo = request.user
    periodo = servicios.periodo_abierto()
    pauta = servicios.snapshot_pauta(yo.delegacion, yo.cargo, periodo)
    if periodo is None or not pauta:
        messages.error(request, "Tu cargo aún no tiene una pauta definida para el período abierto.")
        return redirect("agenda:pantallas:perfil")
    ConfirmacionMetas.objects.update_or_create(
        funcionario=yo, periodo=periodo, defaults={"pauta": pauta, "confirmado_en": timezone.now()})
    messages.success(request, "Compromiso confirmado.")
    return redirect("agenda:pantallas:perfil")


# ---------------------------------------------------------- Mis actividades
@exigir_roles(Rol.FUNCIONARIO, Rol.DELEGADO)
@require_GET
def actividades(request):
    yo = request.user
    partes = [yo.delegacion.nombre if yo.delegacion_id else "", yo.cargo.nombre if yo.cargo_id else yo.rol]
    pagina = _pagina(request, servicios.actividades_de_qs(yo))
    return render_agenda(request, "agenda/pantallas/mis_actividades.html", {
        "actividades": servicios.vistas(pagina.object_list, servicios.numeros_descendentes(pagina)),
        "pagina": pagina,
        "subtitulo": " · ".join(p for p in partes if p),
        "accion_texto": "+ Asignar actividad" if yo.rol == Rol.DELEGADO else "+ Nueva actividad",
    })


def _leer_formulario(request, existente=None):
    yo = request.user
    post = request.POST
    errores = {}
    datos = {
        "fecha_texto": post.get("fecha", ""), "actividad": post.get("actividad", "").strip(),
        "accion": post.get("accion", "").strip(), "contacto": post.get("contacto", "").strip(),
        "fono": post.get("fono", "").strip(), "item_id": post.get("item", ""), "tubo": post.get("tubo") == "1",
        "cargo_id": post.get("cargo", ""), "funcionario_id": post.get("funcionario", ""),
    }
    datos["fecha"] = _fecha(datos["fecha_texto"])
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
            datos["asignado"] = selectores.personal_activo(yo.delegacion_id).filter(
                pk=_entero(datos["funcionario_id"]), cargo_id=_entero(datos["cargo_id"])).first()
            if datos["asignado"] is None:
                errores["funcionario"] = "Seleccione un funcionario de su delegación"
            else:
                asignatario = datos["asignado"]
    datos["item"] = None
    if "funcionario" not in errores and "cargo" not in errores:
        datos["item"] = servicios.items_de(asignatario).filter(pk=_entero(datos["item_id"])).first()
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
            "fecha_texto": (existente.fecha if existente else servicios.hoy()).isoformat(),
            "actividad": existente.actividad if existente else "", "accion": existente.accion if existente else "",
            "contacto": existente.contacto if existente else "", "fono": existente.fono if existente else "",
            "item_id": str(existente.item_id) if existente else "",
            "tubo": existente.ingreso_al_tubo if existente else False, "cargo_id": "", "funcionario_id": "",
        },
        "errores": errores or {},
        "es_delegado": yo.rol == Rol.DELEGADO and existente is None,
        "hoy": servicios.hoy().isoformat(),
    }
    if contexto["es_delegado"]:
        equipo = list(selectores.personal_activo(yo.delegacion_id).select_related("cargo").order_by("first_name", "last_name", "pk"))
        items = Item.objects.filter(activo=True, delegacion_id=yo.delegacion_id).order_by("nombre")
        contexto.update({
            "equipo": equipo,
            "cargos": sorted({(u.cargo_id, u.cargo.nombre) for u in equipo if u.cargo_id}),
            "items_por_cargo": [(i.pk, i.nombre, i.cargo_id) for i in items],
        })
    else:
        contexto["items"] = servicios.items_de(yo)
    return contexto


def _errores_de(errores, exc):
    if exc.campos:
        errores.update(exc.campos)
    else:
        errores["general"] = str(exc)


@exigir_roles(Rol.FUNCIONARIO, Rol.DELEGADO)
@require_http_methods(["GET", "POST"])
def actividad_nueva(request):
    """Funcionario: registra su actividad. Delegado: la asigna a un funcionario de su delegación."""
    if request.method == "POST":
        datos, errores = _leer_formulario(request)
        if not errores:
            try:
                servicios.crear_actividad(request.user, datos, asignado=datos["asignado"])
            except ReglaDeNegocio as exc:
                _errores_de(errores, exc)
            else:
                messages.success(request, "Actividad creada correctamente.")
                return redirect("agenda:pantallas:actividades")
        return render_agenda(request, "agenda/pantallas/nueva_actividad.html", _contexto_formulario(request, None, datos, errores))
    return render_agenda(request, "agenda/pantallas/nueva_actividad.html", _contexto_formulario(request, None))


def _propia(request, pk):
    return get_object_or_404(servicios._base(), pk=pk, funcionario=request.user)


@exigir_roles(Rol.FUNCIONARIO)
@require_http_methods(["GET", "POST"])
def actividad_editar(request, pk):
    modelo = _propia(request, pk)
    vista = VistaActividad(modelo)
    if not vista.editable:
        messages.error(request, "La actividad está en revisión o ya fue aprobada: es de solo lectura.")
        return redirect("agenda:pantallas:actividades")
    if request.method == "POST":
        datos, errores = _leer_formulario(request, existente=vista)
        if not errores:
            try:
                servicios.editar_actividad(request.user, modelo, datos)
            except ReglaDeNegocio as exc:
                _errores_de(errores, exc)
            else:
                messages.success(request, "Cambios guardados.")
                return redirect("agenda:pantallas:actividades")
        return render_agenda(request, "agenda/pantallas/nueva_actividad.html", _contexto_formulario(request, vista, datos, errores))
    return render_agenda(request, "agenda/pantallas/nueva_actividad.html", _contexto_formulario(request, vista))


@exigir_roles(Rol.FUNCIONARIO)
@require_POST
def actividad_tubo(request, pk):
    actividad = get_object_or_404(servicios._base(), pk=pk)
    try:
        servicios.alternar_tubo(request.user, actividad)
    except ReglaDeNegocio as exc:
        messages.error(request, str(exc))
    else:
        messages.success(request, "Se actualizó el ingreso al tubo.")
    return redirect(_destino_seguro(request, "agenda:pantallas:actividades"))


@exigir_roles(Rol.FUNCIONARIO)
@require_POST
def actividad_desactivar(request, pk):
    actividad = get_object_or_404(servicios._base(), pk=pk)
    try:
        servicios.desactivar_actividad(request.user, actividad)
    except ReglaDeNegocio as exc:
        messages.error(request, str(exc))
        return redirect(_destino_seguro(request, "agenda:pantallas:actividades"))
    messages.success(request, "Actividad desactivada.")
    return redirect("agenda:pantallas:actividades")


@exigir_roles(Rol.FUNCIONARIO)
@require_POST
def actividad_evidencia(request, pk):
    actividad = get_object_or_404(servicios._base(), pk=pk)
    try:
        servicios.subir_evidencia(request.user, actividad, request.FILES.get("archivo"), request.POST.get("observacion", ""))
    except ReglaDeNegocio as exc:
        messages.error(request, str(exc))
    else:
        messages.success(request, "Evidencia guardada.")
    return redirect("agenda:pantallas:actividades")


@exigir_roles(*Rol.values)
@require_GET
def evidencia(request, pk):
    """Foto de una actividad: su dueño, su Delegado, quien la vea en el tubo, el Coordinador o el Administrador."""
    actividad = get_object_or_404(Actividad.objects.select_related("funcionario"), pk=pk)
    try:
        ev = actividad.evidencia
    except Evidencia.DoesNotExist:
        raise Http404
    yo = request.user
    permitido = (
        actividad.funcionario_id == yo.pk or actividad.ingresa_agenda or yo.rol in CONSULTA
        or (yo.rol == Rol.DELEGADO and yo.delegacion_id == actividad.funcionario.delegacion_id)
    )
    if not permitido or not ev.archivo:
        raise Http404
    return FileResponse(ev.archivo.open("rb"))


# ------------------------------------------------------------------- El Tubo
@exigir_roles(*Rol.values)
@require_GET
def tubo(request):
    item = request.GET.get("item") or None  # nombre del ítem
    estado = request.GET.get("estado") or None
    funcionario = request.GET.get("funcionario") or None
    if estado and estado not in servicios.ESTADOS:
        return HttpResponseBadRequest("Filtro inválido.")
    if funcionario and not (funcionario.isascii() and funcionario.isdecimal() and len(funcionario) <= 18):
        return HttpResponseBadRequest("Filtro inválido.")
    en_tubo = servicios.tubo_base()
    pagina = _pagina(request, servicios.tubo_qs(item, estado, funcionario))
    return render_agenda(request, "agenda/pantallas/el_tubo.html", {
        "actividades": servicios.vistas(pagina.object_list), "pagina": pagina,
        "nombres_items": sorted(set(en_tubo.values_list("item__nombre", flat=True))),
        "estados": servicios.ESTADOS,
        "funcionarios": get_user_model().objects.filter(actividades__in=en_tubo).distinct().order_by("first_name", "last_name"),
        "f_item": item or "", "f_estado": estado or "", "f_funcionario": funcionario or "",
    })


# ------------------------------------------------------------ Tablero (Delegado)
def _cargos_de(delegacion_id):
    """Cargos activos; primero los que tienen personal en la delegación."""
    cargos = list(Cargo.objects.filter(activo=True).order_by("id"))
    con_personal = set(selectores.personal_activo(delegacion_id).values_list("cargo_id", flat=True))
    return sorted(cargos, key=lambda c: (c.id not in con_personal, c.id))


def _cargo_elegido(request, cargos):
    pk = request.GET.get("cargo") or request.POST.get("cargo")
    elegido = next((c for c in cargos if str(c.pk) == str(pk)), None) if pk else None
    return elegido or (cargos[0] if cargos else None)


@exigir_roles(Rol.DELEGADO)
@require_GET
def dashboard(request):
    yo = request.user
    periodo = selectores.periodo_consulta(request.GET)
    cargos = _cargos_de(yo.delegacion_id)
    cargo = _cargo_elegido(request, cargos)
    equipo = selectores.equipo_delegacion(yo.delegacion_id, periodo)["equipo"]
    miembros = [e for e in equipo if cargo and e["funcionario"].cargo_id == cargo.pk]
    totales = [redondear(e["total"]) for e in miembros]
    return render_agenda(request, "agenda/pantallas/dashboard.html", {
        "periodo": periodo, "cargos": cargos, "cargo": cargo,
        "equipo": [{"funcionario": e["funcionario"], "pct": redondear(e["total"])} for e in miembros],
        "pct": redondear(promedio(e["total"] for e in miembros)) if miembros else 0,
        "en_meta": sum(1 for t in totales if t >= 80), "en_riesgo": sum(1 for t in totales if t < 60),
        "por_validar": servicios.pendientes_de_validar(yo).count(),
    })


@exigir_roles(Rol.DELEGADO, *CONSULTA)
@require_GET
def funcionario_detalle(request, pk):
    if request.user.rol == Rol.DELEGADO:
        persona = selectores.funcionario_delegacion(request.user, pk)  # otra delegación o rol distinto: 404
    else:
        persona = get_object_or_404(get_user_model(), pk=pk, rol=Rol.FUNCIONARIO, is_active=True)
    periodo = selectores.periodo_consulta(request.GET)
    datos = selectores.perfil(persona, periodo)
    filas = [
        {"nombre": f.item.nombre, "peso": f.peso, "meta": f.meta, "avance": f.avance,
         "cum": int(redondear(f.porcentaje)), "pond": f.ponderado}
        for f in datos["filas"]
    ]
    return render_agenda(request, "agenda/pantallas/funcionario_detalle.html", {
        "objetivo": persona, "periodo": periodo, "filas": filas,
        "suma_pesos": sum(f["peso"] for f in filas), "total": int(redondear(datos["total"])),
    })


# ------------------------------------------------------ Ponderaciones (Delegado)
def _filas_borrador(post):
    return [{"nombre": n, "ponderador": p, "meta": m}
            for n, p, m in zip(post.getlist("nombre"), post.getlist("ponderador"), post.getlist("meta"))]


def _filas_del_cargo(delegacion_id, cargo, periodo):
    """Pauta vigente del cargo con el avance del cargo completo (todas las aprobadas de sus funcionarios) contra la
    meta del cargo: es la vista para editar la pauta. El cumplimiento de cada persona sale de `agenda.selectores`."""
    metas = [m for m in selectores.pautas(periodo, delegacion_id).get((delegacion_id, cargo.pk), []) if m.item.activo]
    personal = list(selectores.personal_activo(delegacion_id).filter(cargo_id=cargo.pk))
    avances = selectores.avances_cargo(delegacion_id, periodo).get((delegacion_id, cargo.pk), {})
    filas = []
    for meta in metas:
        avance = avances.get(meta.item_id, 0)
        pct, aporte = cumplimiento_item(meta.peso, meta.objetivo, avance)
        filas.append({"nombre": meta.item.nombre, "peso": meta.peso, "meta": meta.objetivo, "avance": avance,
                      "cum": redondear(pct), "pond": aporte})
    return filas, len(personal)


@exigir_roles(Rol.DELEGADO)
@require_http_methods(["GET", "POST"])
def ponderaciones(request):
    yo = request.user
    periodo = Periodo.objects.filter(abierto=True).first()
    cargos = _cargos_de(yo.delegacion_id)
    cargo = _cargo_elegido(request, cargos)
    borrador, editando = None, False

    if request.method == "POST" and cargo and periodo and yo.delegacion_id:
        borrador = _filas_borrador(request.POST)
        try:
            guardar_pauta(yo.delegacion, cargo, periodo, borrador)
        except PautaInvalida as exc:
            for error in exc.errores:
                messages.error(request, error)
            editando = True
        except ValidationError as exc:
            messages.error(request, " ".join(exc.messages))
            editando = True
        else:
            messages.success(request, "Pauta guardada correctamente.")
            borrador = None

    filas, n_funcionarios = ([], 0)
    if cargo and periodo:
        filas, n_funcionarios = _filas_del_cargo(yo.delegacion_id, cargo, periodo)
    filas_edicion = borrador if borrador is not None else [
        {"nombre": f["nombre"], "ponderador": f["peso"], "meta": f["meta"]} for f in filas]
    return render_agenda(request, "agenda/pantallas/ponderaciones.html", {
        "periodo": periodo, "cargos": cargos, "cargo": cargo, "filas": filas,
        "filas_edicion": filas_edicion, "editando": editando,
        "suma_pesos": sum(f["peso"] for f in filas),
        "total": redondear(sum((f["pond"] for f in filas), CERO)),
        "n_funcionarios": n_funcionarios,
        "avances": {f["nombre"]: f["avance"] for f in filas},
    })


# --------------------------------------------------------- Validación (Delegado)
@exigir_roles(Rol.DELEGADO)
@require_GET
def validacion(request):
    yo = request.user
    return render_agenda(request, "agenda/pantallas/validacion.html", {
        "cola": _pagina(request, servicios.pendientes_de_validar(yo), "cola"),
        "historial": _pagina(request, servicios.historial_de(yo), "hist"),
    })


@exigir_roles(Rol.DELEGADO)
@require_POST
def validar(request, pk):
    actividad = get_object_or_404(Actividad.objects.select_related("funcionario", "evidencia"), pk=pk)
    if actividad.funcionario.delegacion_id != request.user.delegacion_id:
        raise Http404  # una actividad de otra delegación no existe para este Delegado
    aprobar = request.POST.get("accion") == "aprobar"
    try:
        servicios.revisar_actividad(request.user, actividad, aprobar, request.POST.get("motivo", "").strip())
    except ReglaDeNegocio as exc:
        messages.error(request, str(exc))
    else:
        messages.success(request, f"Actividad {actividad.codigo}: {'aprobada' if aprobar else 'rechazada'}.")
    return redirect("agenda:pantallas:validacion")


# ---------------------------------------------------- Coordinador y Administrador
def _delegado_de(delegacion):
    return get_user_model().objects.filter(
        rol=Rol.DELEGADO, is_active=True, delegacion=delegacion).order_by("id").first()


@exigir_roles(*CONSULTA)
@require_GET
def delegaciones(request):
    periodo = selectores.periodo_consulta(request.GET)
    resumen = {z["delegacion"].pk: z for z in selectores.resumen_global(periodo)}
    tarjetas, total_funcionarios = [], 0
    for i, d in enumerate(Delegacion.objects.order_by("id")):
        zona = resumen.get(d.pk)
        n = zona["numero"] if zona else 0
        total_funcionarios += n
        tarjetas.append({
            "delegacion": d, "n": n, "delegado": _delegado_de(d), "color": COLORES[i % len(COLORES)],
            "pct": redondear(zona["total"]) if zona else 0,
        })
    return render_agenda(request, "agenda/pantallas/delegaciones.html", {
        "tarjetas": tarjetas, "total": len(tarjetas), "activas": sum(1 for t in tarjetas if t["delegacion"].activa),
        "total_funcionarios": total_funcionarios, "periodo": periodo,
    })


@exigir_roles(*CONSULTA)
@require_GET
def delegacion_detalle(request, pk):
    """Cada cargo de la delegación con sus funcionarios y su porcentaje (lista; sin árbol arrastrable)."""
    d = get_object_or_404(Delegacion, pk=pk)
    periodo = selectores.periodo_consulta(request.GET)
    equipo = selectores.equipo_delegacion(d.pk, periodo)
    grupos = []
    for cargo in Cargo.objects.filter(activo=True).order_by("id"):
        miembros = [e for e in equipo["equipo"] if e["funcionario"].cargo_id == cargo.pk]
        if not miembros:
            continue
        grupos.append({
            "cargo": cargo,
            "miembros": [{"funcionario": e["funcionario"], "pct": redondear(e["total"])} for e in miembros],
            "pct": redondear(promedio(e["total"] for e in miembros)),
        })
    return render_agenda(request, "agenda/pantallas/delegacion_detalle.html", {
        "delegacion": d, "delegado": _delegado_de(d), "grupos": grupos, "periodo": periodo,
        "pct": redondear(equipo["total"]) if equipo["equipo"] else 0,
        "n_funcionarios": sum(len(g["miembros"]) for g in grupos),
    })


@exigir_roles(Rol.ADMINISTRADOR)
@require_GET
def panel_admin(request):
    return render_agenda(request, "agenda/pantallas/panel_admin.html", {
        "periodo_abierto": Periodo.objects.filter(abierto=True).first(),
        "delegaciones_activas": Delegacion.objects.filter(activa=True).count(),
        "cargos_activos": Cargo.objects.filter(activo=True).count(),
        "usuarios_activos": get_user_model().objects.filter(is_active=True).count(),
    })
