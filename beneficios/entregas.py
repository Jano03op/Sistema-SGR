"""Entrega, estados y auditoría de la inscripción (S7, S9, RN-08, RN-12, RN-23).

Estados decididos para el proceso (L22, L23): ``inscrita`` → ``validada`` →
``entregada``, y ``anulada`` desde ``inscrita`` o ``validada``. Nunca se sale de
``entregada`` y no hay retrocesos. Validar y entregar los puede hacer el
Delegado de la delegación **y** el Funcionario asignado; anular queda en el
Delegado. Confirmar el punto sigue siendo del Delegado y es T4.

La entrega se registra solo con la marca de entregado, la fecha y el
responsable (S9, RN-23): no se adjuntan archivos, fotos ni firmas, y no se puede
duplicar porque ``entregada`` no admite más transiciones.

Auditoría (RN-12): se reutiliza la constancia que ya existe en
``organizacion.RegistroAuditoria`` a través de ``registrar_auditoria``. Sirve
tal cual —actor, fecha y hora, detalle y supervivencia a la baja de la cuenta—
y evita una segunda tabla de auditoría que habría que consultar aparte. La
acción se registra como ``modificacion``, que es lo que la transición hace sobre
la inscripción, y el detalle guarda los estados, nunca datos del menor. La
única diferencia con ``organizacion`` es que allí el catálogo de acciones no
tiene una entrada propia para un cambio de estado, y agregarla exigiría tocar
ese módulo y su migración sin aportar nada a la regla.
"""

from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.http import Http404
from django.utils import timezone

from cuentas.models import Usuario
from cuentas.validadores import Rol
from organizacion.models import RegistroAuditoria, registrar_auditoria

from .models import Inscripcion

Estado = Inscripcion.Estado

#: Transiciones admitidas desde cada estado (L22). ``entregada`` y ``anulada``
#: son finales: no admiten ninguna salida, así que la entrega no se duplica.
TRANSICIONES = {
    Estado.INSCRITA: frozenset({Estado.VALIDADA, Estado.ANULADA}),
    Estado.VALIDADA: frozenset({Estado.ENTREGADA, Estado.ANULADA}),
    Estado.ENTREGADA: frozenset(),
    Estado.ANULADA: frozenset(),
}
ETIQUETAS = dict(Estado.choices)
MODELO_AUDITADO = Inscripcion._meta.model_name


def _vigente(actor):
    """Cuenta vigente del actor, releída de la base y nunca la de la sesión."""
    return (Usuario.objects.select_related('delegacion')
            .filter(pk=getattr(actor, 'pk', None)).first())


def _alcance(vigente, inscripcion, destino):
    """True si esa cuenta vigente puede aplicar esa transición a esa inscripción.

    El Delegado solo actúa en su delegación; el Funcionario, solo en la
    inscripción que tiene asignada. Anular no lo puede hacer el Funcionario.
    """
    if vigente is None or not vigente.is_active:
        return False
    if destino == Estado.ANULADA:
        return (vigente.rol == Rol.DELEGADO
                and vigente.delegacion_id == inscripcion.delegacion_id)
    if vigente.rol == Rol.DELEGADO:
        return vigente.delegacion_id == inscripcion.delegacion_id
    if vigente.rol == Rol.FUNCIONARIO:
        return inscripcion.funcionario_asignado_id == vigente.pk
    return False


def destinos_disponibles(inscripcion, actor):
    """Destinos que el actor puede aplicar ahora; no escribe ni lanza errores."""
    vigente = _vigente(actor)
    return frozenset(
        destino for destino in TRANSICIONES.get(inscripcion.estado, frozenset())
        if _alcance(vigente, inscripcion, destino))


def valida_transicion(estado_actual, destino):
    """Comprueba la secuencia de estados y explica por qué se rechaza."""
    if destino not in Estado.values:
        raise ValidationError('El estado de destino no es válido.')
    if destino in TRANSICIONES.get(estado_actual, frozenset()):
        return
    if estado_actual == Estado.ENTREGADA:
        raise ValidationError(
            'La inscripción ya tiene una entrega registrada y no admite cambios de estado.')
    if estado_actual == Estado.ANULADA:
        raise ValidationError(
            'La inscripción está anulada y no admite cambios de estado.')
    if estado_actual == Estado.INSCRITA and destino == Estado.ENTREGADA:
        raise ValidationError(
            'La inscripción debe validarse antes de registrar la entrega.')
    raise ValidationError(
        f'La inscripción no puede pasar de «{ETIQUETAS[estado_actual]}» '
        f'a «{ETIQUETAS[destino]}».')


def transicionar(inscripcion, *, destino, actor):
    """Aplica una transición autorizada, la audita y devuelve la inscripción.

    La fila se bloquea durante la transacción para que dos acciones simultáneas
    no lean el mismo estado anterior: la segunda encuentra el estado ya escrito
    y la regla la rechaza, sin duplicar la entrega ni la auditoría.
    """
    with transaction.atomic():
        guardada = (Inscripcion.objects.select_for_update()
                    .select_related('delegacion', 'festividad')
                    .filter(pk=inscripcion.pk).first())
        if guardada is None:
            raise Http404('La inscripción no existe.')
        vigente = _vigente(actor)
        if not _alcance(vigente, guardada, destino):
            raise PermissionDenied('La inscripción no está a su alcance.')
        valida_transicion(guardada.estado, destino)
        anterior = guardada.estado
        guardada.estado = destino
        if destino == Estado.ENTREGADA:
            # Marca, fecha y responsable; sin archivo, foto ni firma (RN-23).
            guardada.entregado_en = timezone.now()
            guardada.entregado_por = vigente
        guardada.save()
        _registrar_transicion(guardada, actor=vigente, anterior=anterior)
        return guardada


def validar(inscripcion, *, actor):
    """Validar: Delegado de la delegación o Funcionario asignado (S7, L23)."""
    return transicionar(inscripcion, destino=Estado.VALIDADA, actor=actor)


def entregar(inscripcion, *, actor):
    """Registrar la entrega: marca, fecha y responsable, sin adjuntos (S9)."""
    return transicionar(inscripcion, destino=Estado.ENTREGADA, actor=actor)


def anular(inscripcion, *, actor):
    """Anular una inscripción sin entrega; solo el Delegado de la delegación."""
    return transicionar(inscripcion, destino=Estado.ANULADA, actor=actor)


def _registrar_transicion(inscripcion, *, actor, anterior):
    """Deja constancia del cambio de estado con actor, fecha y hora (RN-12)."""
    registrar_auditoria(
        inscripcion, actor=actor, accion=RegistroAuditoria.Accion.MODIFICACION,
        detalle={
            'origen': 'beneficios.transicion',
            'campos': ['estado'],
            'estado_anterior': anterior,
            'estado_nuevo': inscripcion.estado,
        })


def auditorias_de(inscripcion, limite=50):
    """Cambios de estado de la inscripción, en orden cronológico (RN-12).

    La confirmación del punto (T4a) se auditó con el mismo mecanismo pero no es
    un cambio de estado: se rotula «Puntaje confirmado» para que la fila del
    detalle se lea sin inventar una transición.
    """
    from .puntajes import ORIGEN_AUDITORIA

    registros = list(RegistroAuditoria.objects
                     .filter(modelo=MODELO_AUDITADO, objeto_id=inscripcion.pk)
                     .select_related('actor')
                     .order_by('fecha', 'pk')[:limite])
    for registro in registros:
        detalle = registro.detalle or {}
        registro.estado_anterior = ETIQUETAS.get(detalle.get('estado_anterior'), '')
        registro.estado_nuevo = ETIQUETAS.get(detalle.get('estado_nuevo'), '')
        if detalle.get('origen') == ORIGEN_AUDITORIA:
            registro.estado_nuevo = 'Puntaje confirmado'
    return registros
