"""Reglas de la agenda sobre las actividades del equipo (actividades.Actividad / Evidencia / Validacion).

El estado que se muestra en pantalla se deriva de la evidencia:
  sin evidencia            -> «En curso» (o «Por hacer» si la asignó un Delegado y aún no se comienza)
  evidencia pendiente      -> «En revisión»  (solo lectura para su dueño)
  evidencia aprobada       -> «Finalizado»   (cuenta para el cumplimiento)
  evidencia rechazada      -> «En curso»     (con el motivo; se corrige subiendo otra foto)
"""
from django import forms
from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.db.models import Q

from actividades.models import Actividad, Evidencia, Validacion
from cuentas.validadores import Rol

from .avisos import avisar
from .models import Aviso, DatosActividad

E = Evidencia.Estado

POR_HACER, EN_CURSO, EN_REVISION, FINALIZADO = "Por hacer", "En curso", "En revisión", "Finalizado"
ESTADOS = [POR_HACER, EN_CURSO, EN_REVISION, FINALIZADO]

# Campo del modelo del equipo -> campo del formulario de la agenda.
CAMPOS_FORMULARIO = {
    "descripcion": "actividad", "telefono": "fono", "fecha": "fecha", "item": "item",
    "accion": "accion", "contacto": "contacto",
}


class ReglaDeNegocio(Exception):
    """Operación rechazada por una regla del sistema; el mensaje es para el usuario."""

    def __init__(self, mensaje, campos=None):
        super().__init__(mensaje)
        self.campos = campos or {}


def _como_regla(error):
    """Convierte un ValidationError del modelo del equipo en mensajes por campo del formulario."""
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


def _datos(actividad):
    return getattr(actividad, "datos_agenda", None)


def estado_de(actividad):
    evidencia = _evidencia(actividad)
    if evidencia is None:
        datos = _datos(actividad)
        return POR_HACER if (datos is not None and not datos.iniciada) else EN_CURSO
    return {E.PENDIENTE: EN_REVISION, E.APROBADA: FINALIZADO, E.RECHAZADA: EN_CURSO}[evidencia.estado]


class VistaActividad:
    """Una actividad lista para mostrar, con los nombres de campo del diseño de la agenda."""

    def __init__(self, actividad, numero=0):
        ev = _evidencia(actividad)
        datos = _datos(actividad)
        self.actividad_modelo = actividad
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
        self.evidencia = ev.archivo if (ev is not None and ev.archivo) else None
        self.evidencia_obj = ev
        self.verificada = ev is not None and ev.estado == E.APROBADA
        self.bloqueada = ev is not None and ev.estado == E.PENDIENTE
        self.rechazada = ev is not None and ev.estado == E.RECHAZADA
        self.resultado = f"Rechazada: {ev.observacion}" if self.rechazada else ("Aprobada" if self.verificada else "")
        self.estado = estado_de(actividad)
        self.editable = not self.bloqueada and not self.verificada
        self.asignada_por = datos.creada_por if datos is not None else None
        self.nota_evidencia = datos.nota_evidencia if datos is not None else ""


def vistas(queryset, numeros=None):
    """Envuelve actividades para mostrarlas; `numeros` fija el N° de cada fila (por defecto 1, 2, 3...)."""
    numeros = list(numeros) if numeros is not None else None
    return [
        VistaActividad(a, numeros[i] if numeros is not None else i + 1)
        for i, a in enumerate(queryset)
    ]


def numeros_descendentes(pagina):
    """N° de cada fila de una página ordenada de la más nueva a la más antigua (la más antigua es la 1)."""
    return [pagina.paginator.count - (pagina.start_index() - 1) - i for i in range(len(pagina.object_list))]


def _base():
    return (
        Actividad.objects.select_related("item", "funcionario", "evidencia", "datos_agenda")
        .exclude(datos_agenda__desactivada=True)
    )


# ---------------------------------------------------------------- consultas
def actividades_de_qs(usuario):
    """Funcionario: las suyas. Delegado: las que asignó a su equipo. De la más nueva a la más antigua."""
    qs = _base()
    qs = qs.filter(datos_agenda__creada_por=usuario) if usuario.rol == Rol.DELEGADO else qs.filter(funcionario=usuario)
    return qs.order_by("-fecha", "-pk")


def actividades_de(usuario):
    return vistas(actividades_de_qs(usuario))


def _filtro_estado(estado):
    sin_evidencia = Q(evidencia__isnull=True)
    if estado == EN_REVISION:
        return Q(evidencia__estado=E.PENDIENTE)
    if estado == FINALIZADO:
        return Q(evidencia__estado=E.APROBADA)
    if estado == POR_HACER:
        return sin_evidencia & Q(datos_agenda__iniciada=False)
    if estado == EN_CURSO:
        return Q(evidencia__estado=E.RECHAZADA) | (sin_evidencia & ~Q(datos_agenda__iniciada=False))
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


def actividades_del_tubo(item=None, estado=None, funcionario=None):
    return vistas(tubo_qs(item, estado, funcionario))


def items_de(funcionario):
    """Ítems activos del cargo y la delegación del funcionario."""
    from indicadores.models import Item

    if funcionario.cargo_id is None or funcionario.delegacion_id is None:
        return Item.objects.none()
    return Item.objects.filter(
        activo=True, cargo_id=funcionario.cargo_id, delegacion_id=funcionario.delegacion_id
    ).order_by("nombre")


def delegados_de(delegacion):
    if delegacion is None:
        return []
    return list(get_user_model().objects.filter(rol=Rol.DELEGADO, is_active=True, delegacion=delegacion))


# ------------------------------------------------------------------ escritura
def _exigir_dueno(usuario, actividad):
    if actividad.funcionario_id != usuario.id:
        raise ReglaDeNegocio("Solo puedes modificar tus propias actividades.")
    datos = _datos(actividad)
    if datos is not None and datos.desactivada:
        raise ReglaDeNegocio("La actividad está desactivada.")


def _exigir_editable(usuario, actividad):
    _exigir_dueno(usuario, actividad)
    if not actividad.puede_editar(usuario):
        ev = _evidencia(actividad)
        if ev is not None and ev.estado == E.APROBADA:
            raise ReglaDeNegocio("La actividad ya fue aprobada y no se puede modificar.")
        raise ReglaDeNegocio("La actividad está en revisión y es de solo lectura.")


def _validar_item(funcionario, item):
    if item is None or not items_de(funcionario).filter(pk=item.pk).exists():
        raise ReglaDeNegocio("El ítem no corresponde al cargo y la delegación del funcionario.", {"item": "Seleccione un ítem"})


def _marcar_iniciada(actividad, **extra):
    DatosActividad.objects.update_or_create(actividad=actividad, defaults={"iniciada": True, **extra})


def _aplicar(actividad, datos):
    actividad.fecha = datos["fecha"]
    actividad.descripcion = datos["actividad"]
    actividad.accion = datos.get("accion", "")
    actividad.contacto = datos.get("contacto", "")
    actividad.telefono = datos.get("fono", "")
    actividad.ingresa_agenda = bool(datos.get("tubo"))
    actividad.item = datos["item"]


@transaction.atomic
def crear_actividad(creador, datos, asignado=None):
    """Un Funcionario la crea para sí («En curso»); un Delegado la asigna a un funcionario activo
    de su delegación («Por hacer») y el funcionario recibe un aviso."""
    if creador.rol == Rol.DELEGADO:
        if asignado is None:
            raise ReglaDeNegocio("Selecciona el funcionario al que asignarás la actividad.")
        if asignado.rol != Rol.FUNCIONARIO or asignado.delegacion_id != creador.delegacion_id:
            raise ReglaDeNegocio("Solo puedes asignar actividades a funcionarios de tu delegación.")
        if not asignado.is_active:
            raise ReglaDeNegocio("El funcionario seleccionado está inactivo.")
    elif creador.rol == Rol.FUNCIONARIO:
        asignado = creador
    else:
        raise ReglaDeNegocio("Tu rol no puede registrar actividades.")
    _validar_item(asignado, datos["item"])

    actividad = Actividad(funcionario=asignado)
    _aplicar(actividad, datos)
    try:
        actividad.save()  # el modelo del equipo valida período abierto, ítem, teléfono y descripción
    except ValidationError as error:
        raise _como_regla(error)
    if asignado.id != creador.id:
        DatosActividad.objects.create(actividad=actividad, creada_por=creador, iniciada=False)
        avisar([asignado], f"{creador.get_full_name()} te asignó la actividad {actividad.codigo}", Aviso.Tipo.INFO, actividad)
    return actividad


@transaction.atomic
def editar_actividad(usuario, actividad, datos):
    _exigir_editable(usuario, actividad)
    _validar_item(usuario, datos["item"])
    _aplicar(actividad, datos)
    try:
        actividad.save()
    except ValidationError as error:
        raise _como_regla(error)
    _marcar_iniciada(actividad)
    return actividad


def alternar_tubo(usuario, actividad):
    """Marca o retira la actividad del tubo. No cambia nada más (no vuelve a validar el período)."""
    _exigir_dueno(usuario, actividad)
    ev = _evidencia(actividad)
    if ev is not None and ev.estado == E.PENDIENTE:
        raise ReglaDeNegocio("La actividad está en revisión y es de solo lectura.")
    Actividad.objects.filter(pk=actividad.pk).update(ingresa_agenda=not actividad.ingresa_agenda)
    actividad.ingresa_agenda = not actividad.ingresa_agenda
    return actividad


def desactivar_actividad(usuario, actividad):
    _exigir_editable(usuario, actividad)
    DatosActividad.objects.update_or_create(actividad=actividad, defaults={"desactivada": True})
    return actividad


def _verificar_imagen(archivo):
    """Comprueba con Pillow que el archivo sea realmente una imagen (no solo su extensión)."""
    try:
        forms.ImageField().clean(archivo)
    except ValidationError as error:
        raise ReglaDeNegocio(" ".join(error.messages))


@transaction.atomic
def subir_evidencia(usuario, actividad, archivo, nota=""):
    """Sin evidencia: la crea (queda «En revisión»). Rechazada: la reemplaza (vuelve a revisión)."""
    _exigir_dueno(usuario, actividad)
    if archivo is None:
        raise ReglaDeNegocio("Selecciona una imagen.")
    _verificar_imagen(archivo)
    ev = _evidencia(actividad)
    try:
        if ev is None:
            Evidencia.objects.create(actividad=actividad, archivo=archivo)
        elif ev.estado == E.RECHAZADA:
            ev.corregir(usuario, archivo)
        else:
            raise ReglaDeNegocio("La actividad ya tiene una evidencia en revisión o aprobada.")
    except ValidationError as error:
        raise ReglaDeNegocio(" ".join(error.messages))
    except PermissionDenied as error:
        raise ReglaDeNegocio(str(error))
    _marcar_iniciada(actividad, nota_evidencia=(nota or "")[:255])
    return actividad


def puede_revisar(revisor, actividad):
    """Solo el Delegado activo de la delegación del funcionario valida (acuerdo del equipo)."""
    return (
        revisor.is_active and revisor.rol == Rol.DELEGADO
        and revisor.delegacion_id == actividad.funcionario.delegacion_id
    )


@transaction.atomic
def revisar_actividad(revisor, actividad, aprobar, motivo=""):
    if not puede_revisar(revisor, actividad):
        raise ReglaDeNegocio("No tienes permiso para validar esta actividad.")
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


def pendientes_de_validar(delegado):
    return (
        Evidencia.objects.filter(estado=E.PENDIENTE, actividad__funcionario__delegacion_id=delegado.delegacion_id)
        .exclude(actividad__datos_agenda__desactivada=True)
        .select_related("actividad__funcionario", "actividad__item", "actividad__datos_agenda")
        .order_by("subida_en", "pk")
    )


def historial_de(delegado):
    return (
        Validacion.objects.filter(evidencia__actividad__funcionario__delegacion_id=delegado.delegacion_id)
        .select_related("evidencia__actividad__funcionario", "evidencia__actividad__item", "verificador")
        .order_by("-registrada_en", "-pk")
    )
