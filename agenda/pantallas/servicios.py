"""Reglas de las pantallas de la agenda sobre los modelos de Actividades (Actividad, Evidencia, Validacion).

El estado que se muestra se deriva de la evidencia:
  sin evidencia, asignada por un Delegado   -> «Por hacer»
  sin evidencia, registrada por su dueño    -> «En curso»
  evidencia pendiente                       -> «En revisión»  (solo lectura)
  evidencia aprobada                        -> «Finalizado»   (cuenta para el cumplimiento)
  evidencia rechazada                       -> «En curso»     (con el motivo; se corrige con otra foto)
Asignar, aprobar, rechazar y corregir usan las operaciones de Actividades; la agenda solo guarda aparte lo que
ese modelo no tiene (desactivar y la nota del funcionario).
"""
from django import forms
from django.core.exceptions import PermissionDenied, ValidationError
from django.db.models import Q
from django.utils import timezone

from actividades.models import Actividad, Evidencia, Validacion
from actividades.servicios import asignar_actividad
from cuentas.validadores import Rol

from ..models import DatosActividad

E = Evidencia.Estado

POR_HACER, EN_CURSO, EN_REVISION, FINALIZADO = "Por hacer", "En curso", "En revisión", "Finalizado"
ESTADOS = [POR_HACER, EN_CURSO, EN_REVISION, FINALIZADO]

# Campo del modelo -> campo del formulario
CAMPOS_FORMULARIO = {
    "descripcion": "actividad", "telefono": "fono", "fecha": "fecha", "item": "item",
    "accion": "accion", "contacto": "contacto",
}


MENSAJE_TUBO = ("Solo las tareas a futuro pueden ir al tubo: elige una fecha posterior a hoy "
                "o desactiva el interruptor.")
MENSAJE_TUBO_ALTERNAR = "Solo las tareas con fecha posterior a hoy pueden ir al tubo."


def hoy():
    """La fecha de hoy en la zona horaria del proyecto (America/Santiago)."""
    return timezone.localdate()


def es_futura(fecha):
    return fecha is not None and fecha > hoy()


def _validar_tubo(datos, actividad=None):
    """El tubo es para tareas a futuro (requieren tiempo o contactar a más personas), no para lo que se hace hoy.

    Una actividad que ya estaba en el tubo con la misma fecha conserva su marca aunque esa fecha ya haya llegado.
    """
    if not datos.get("tubo") or es_futura(datos.get("fecha")):
        return
    if actividad is not None and actividad.ingresa_agenda and actividad.fecha == datos.get("fecha"):
        return
    raise ReglaDeNegocio(MENSAJE_TUBO, {"fecha": MENSAJE_TUBO})


class ReglaDeNegocio(Exception):
    """Operación rechazada por una regla del sistema; el mensaje es para el usuario."""

    def __init__(self, mensaje, campos=None):
        super().__init__(mensaje)
        self.campos = campos or {}


def _como_regla(error):
    """Convierte un ValidationError del modelo en mensajes por campo del formulario."""
    if hasattr(error, "message_dict"):
        campos, generales = {}, []
        for campo, mensajes in error.message_dict.items():
            destino = CAMPOS_FORMULARIO.get(campo)
            if destino:
                campos[destino] = " ".join(mensajes)
            else:
                generales.extend(mensajes)
        return ReglaDeNegocio(" ".join(generales) or "Revisa los datos ingresados.", campos)
    return ReglaDeNegocio(" ".join(error.messages))


# ----------------------------------------------------------- lectura de estado
def _evidencia(actividad):
    try:
        return actividad.evidencia
    except Evidencia.DoesNotExist:
        return None


def estado_de(actividad):
    ev = _evidencia(actividad)
    if ev is None:
        return POR_HACER if actividad.asignada_por_id else EN_CURSO
    return {E.PENDIENTE: EN_REVISION, E.APROBADA: FINALIZADO, E.RECHAZADA: EN_CURSO}[ev.estado]


def _nota(actividad):
    try:
        return actividad.datos_agenda.nota_evidencia
    except DatosActividad.DoesNotExist:
        return ""


class VistaActividad:
    """Una actividad lista para mostrar, con los nombres de campo del diseño."""

    def __init__(self, actividad, numero=0):
        ev = _evidencia(actividad)
        self.pk = actividad.pk
        self.numero = numero
        self.codigo = actividad.codigo
        self.fecha = actividad.fecha
        self.actividad = actividad.descripcion
        self.accion = actividad.accion
        self.contacto = actividad.contacto
        self.fono = actividad.telefono
        self.ingreso_al_tubo = actividad.ingresa_agenda
        self.item = actividad.item
        self.item_id = actividad.item_id
        self.funcionario = actividad.funcionario
        self.funcionario_id = actividad.funcionario_id
        self.asignada_por = actividad.asignada_por
        self.evidencia = ev.archivo if (ev is not None and ev.archivo) else None
        self.verificada = ev is not None and ev.estado == E.APROBADA
        self.bloqueada = ev is not None and ev.estado == E.PENDIENTE
        self.rechazada = ev is not None and ev.estado == E.RECHAZADA
        self.resultado = f"Rechazada: {ev.observacion}" if self.rechazada else ("Aprobada" if self.verificada else "")
        self.nota = _nota(actividad)
        self.estado = estado_de(actividad)
        self.editable = not self.bloqueada and not self.verificada
        self.fecha_futura = es_futura(actividad.fecha)


def vistas(queryset, numeros=None):
    """Envuelve actividades para mostrarlas; `numeros` fija el N° de cada fila (por defecto 1, 2, 3...)."""
    numeros = list(numeros) if numeros is not None else None
    return [VistaActividad(a, numeros[i] if numeros is not None else i + 1) for i, a in enumerate(queryset)]


def numeros_descendentes(pagina):
    """N° de cada fila de una página ordenada de la más nueva a la más antigua (la más antigua es la 1)."""
    return [pagina.paginator.count - (pagina.start_index() - 1) - i for i in range(len(pagina.object_list))]


def _base():
    return (
        Actividad.objects.select_related("item", "funcionario", "evidencia", "asignada_por", "datos_agenda")
        .exclude(datos_agenda__desactivada=True)
    )


# ---------------------------------------------------------------- consultas
def actividades_de_qs(usuario):
    """Funcionario: las suyas. Delegado: las que asignó a su equipo. De la más nueva a la más antigua."""
    qs = _base()
    qs = qs.filter(asignada_por=usuario) if usuario.rol == Rol.DELEGADO else qs.filter(funcionario=usuario)
    return qs.order_by("-fecha", "-pk")


def _filtro_estado(estado):
    sin_evidencia = Q(evidencia__isnull=True)
    if estado == EN_REVISION:
        return Q(evidencia__estado=E.PENDIENTE)
    if estado == FINALIZADO:
        return Q(evidencia__estado=E.APROBADA)
    if estado == POR_HACER:
        return sin_evidencia & Q(asignada_por__isnull=False)
    if estado == EN_CURSO:
        return Q(evidencia__estado=E.RECHAZADA) | (sin_evidencia & Q(asignada_por__isnull=True))
    return Q()


def tubo_base():
    return _base().filter(ingresa_agenda=True)


def tubo_qs(item=None, estado=None, funcionario=None):
    qs = tubo_base()
    if item:
        qs = qs.filter(item__nombre=item)
    if estado:
        qs = qs.filter(_filtro_estado(estado))
    if funcionario:
        qs = qs.filter(funcionario_id=funcionario)
    return qs.order_by("-fecha", "-pk")


def items_de(funcionario):
    """Ítems activos del cargo y la delegación del funcionario."""
    from indicadores.models import Item

    if funcionario.cargo_id is None or funcionario.delegacion_id is None:
        return Item.objects.none()
    return Item.objects.filter(
        activo=True, cargo_id=funcionario.cargo_id, delegacion_id=funcionario.delegacion_id).order_by("nombre")


def pendientes_de_validar(delegado):
    return (
        Evidencia.objects.filter(estado=E.PENDIENTE, actividad__funcionario__delegacion_id=delegado.delegacion_id)
        .select_related("actividad__funcionario", "actividad__item")
        .order_by("subida_en", "pk")
    )


def historial_de(delegado):
    return (
        Validacion.objects.filter(evidencia__actividad__funcionario__delegacion_id=delegado.delegacion_id)
        .select_related("evidencia__actividad__funcionario", "evidencia__actividad__item", "verificador")
        .order_by("-registrada_en", "-pk")
    )


# ------------------------------------------------------------------ escritura
def _exigir_dueno(usuario, actividad):
    if actividad.funcionario_id != usuario.id:
        raise ReglaDeNegocio("Solo puedes modificar tus propias actividades.")


def _aplicar(actividad, datos):
    actividad.fecha = datos["fecha"]
    actividad.descripcion = datos["actividad"]
    actividad.accion = datos.get("accion", "")
    actividad.contacto = datos.get("contacto", "")
    actividad.telefono = datos.get("fono", "")
    actividad.ingresa_agenda = bool(datos.get("tubo"))
    actividad.item = datos["item"]


def crear_actividad(creador, datos, asignado=None):
    """Un Funcionario la crea para sí («En curso»). Un Delegado la asigna a un funcionario de su
    delegación con la operación canónica de asignación («Por hacer»)."""
    _validar_tubo(datos)
    if creador.rol == Rol.DELEGADO:
        if asignado is None:
            raise ReglaDeNegocio("Selecciona el funcionario al que asignarás la actividad.")
        actividad = Actividad(funcionario=asignado)
        _aplicar(actividad, datos)
        try:
            return asignar_actividad(creador, actividad)
        except ValidationError as error:
            raise _como_regla(error)
        except PermissionDenied as error:
            raise ReglaDeNegocio(str(error))
    if creador.rol != Rol.FUNCIONARIO:
        raise ReglaDeNegocio("Tu rol no puede registrar actividades.")
    actividad = Actividad(funcionario=creador)
    _aplicar(actividad, datos)
    try:
        actividad.save()  # el modelo valida período abierto, ítem, teléfono y descripción
    except ValidationError as error:
        raise _como_regla(error)
    return actividad


def editar_actividad(usuario, actividad, datos):
    _exigir_dueno(usuario, actividad)
    if not actividad.puede_editar(usuario):
        raise ReglaDeNegocio("La actividad está en revisión o ya fue aprobada: es de solo lectura.")
    _validar_tubo(datos, actividad)
    _aplicar(actividad, datos)
    try:
        actividad.save()
    except ValidationError as error:
        raise _como_regla(error)
    return actividad


def alternar_tubo(usuario, actividad):
    """Marca o retira la actividad del tubo. No cambia nada más (no vuelve a validar el período)."""
    _exigir_dueno(usuario, actividad)
    ev = _evidencia(actividad)
    if ev is not None and ev.estado == E.PENDIENTE:
        raise ReglaDeNegocio("La actividad está en revisión y es de solo lectura.")
    nuevo = not actividad.ingresa_agenda
    if nuevo and not es_futura(actividad.fecha):
        raise ReglaDeNegocio(MENSAJE_TUBO_ALTERNAR)  # retirarla del tubo siempre se puede
    Actividad.objects.filter(pk=actividad.pk).update(ingresa_agenda=nuevo)
    actividad.ingresa_agenda = nuevo
    return actividad


def _verificar_imagen(archivo):
    """Comprueba con Pillow que el archivo sea realmente una imagen (no solo su extensión)."""
    try:
        forms.ImageField().clean(archivo)
    except ValidationError as error:
        raise ReglaDeNegocio(" ".join(error.messages))


def subir_evidencia(usuario, actividad, archivo, nota=""):
    """Sin evidencia: la crea (queda «En revisión»). Rechazada: la reemplaza (vuelve a revisión)."""
    _exigir_dueno(usuario, actividad)
    if archivo is None:
        raise ReglaDeNegocio("Selecciona una imagen.")
    _verificar_imagen(archivo)
    ev = _evidencia(actividad)
    try:
        if ev is None:
            nueva = Evidencia(actividad=actividad, archivo=archivo)
            nueva._verificar_periodo_abierto()
            nueva.save()
        elif ev.estado == E.RECHAZADA:
            ev.corregir(usuario, archivo)
        else:
            raise ReglaDeNegocio("La actividad ya tiene una evidencia en revisión o aprobada.")
    except ValidationError as error:
        raise ReglaDeNegocio(" ".join(error.messages))
    except PermissionDenied as error:
        raise ReglaDeNegocio(str(error))
    DatosActividad.objects.update_or_create(actividad=actividad, defaults={"nota_evidencia": (nota or "").strip()[:255]})
    return actividad


def desactivar_actividad(usuario, actividad):
    """El dueño desactiva una actividad suya que aún se puede editar (sin evidencia o rechazada)."""
    _exigir_dueno(usuario, actividad)
    if not actividad.puede_editar(usuario):
        raise ReglaDeNegocio("La actividad está en revisión o ya fue aprobada: no se puede desactivar.")
    DatosActividad.objects.update_or_create(actividad=actividad, defaults={"desactivada": True})
    return actividad


def revisar_actividad(revisor, actividad, aprobar, motivo=""):
    """Aprueba o rechaza (con motivo) con las operaciones de Evidencia; solo el Delegado de la delegación."""
    ev = _evidencia(actividad)
    if ev is None or ev.estado != E.PENDIENTE:
        raise ReglaDeNegocio("Solo se pueden validar actividades en revisión.")
    try:
        if aprobar:
            ev.aprobar(revisor)
        else:
            if not motivo.strip():
                raise ReglaDeNegocio("Indica el motivo del rechazo.")
            ev.rechazar(revisor, motivo[:255])
    except ValidationError as error:
        raise ReglaDeNegocio(" ".join(error.messages))
    except PermissionDenied as error:
        raise ReglaDeNegocio(str(error))
    return actividad


# ------------------------------------------------------------ pauta y compromiso
def periodo_abierto():
    from indicadores.models import Periodo

    return Periodo.objects.filter(abierto=True).first()


def snapshot_pauta(delegacion, cargo, periodo):
    """Pauta del cargo en la delegación tal como está hoy (para comparar con la que confirmó el funcionario)."""
    from indicadores.models import MetaItem

    if delegacion is None or cargo is None or periodo is None:
        return []
    metas = (
        MetaItem.objects.filter(periodo=periodo, item__delegacion=delegacion, item__cargo=cargo, item__activo=True)
        .select_related("item").order_by("item__nombre", "pk")
    )
    return [{"item": m.item.nombre, "peso": m.peso, "objetivo": float(m.objetivo)} for m in metas]
