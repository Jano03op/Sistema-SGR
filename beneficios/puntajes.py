"""Confirmación del punto por el Delegado (T4a y T4b: S4, S7, RN-14, RN-15,
RN-20, RN-22).

:func:`confirmar_puntaje` aplica la regla; :func:`items_confirmables` y
:func:`motivo_sin_items` exponen a la pantalla del detalle exactamente el mismo
universo de ítems válidos y el motivo cuando no hay ninguno, para que el
selector de la pantalla y el rechazo del servicio no puedan divergir.

El equipo decidió que la confirmación **deriva una actividad**, no un registro de
puntaje paralelo (L33): así el aporte entra por el único camino que ya suman la
agenda, el perfil y el tope del 120 %, sin una segunda regla que mantener. La
actividad derivada queda marcada con ``Actividad.origen='beneficio'``.

Quién confirma y qué se confirma:

- Solo el Delegado de la delegación de la inscripción, y solo cuando la entrega
  ya está registrada: sin entrega no hay punto (RN-14, RN-15).
- El ítem debe estar activo y corresponder a la delegación y al cargo del
  Funcionario **asignado**, porque el punto acredita siempre al asignado aunque
  otro registre la entrega (S7, RN-22). El Funcionario, el Coordinador y el
  Administrador no confirman.
- La actividad se crea a nombre del Funcionario asignado y con la **fecha de la
  entrega**, no con la de la confirmación: el hecho ocurrió cuando se entregó.

Por qué la constancia queda aprobada sin pasar por la revisión de evidencias
(``Evidencia.aprobar``): la aprobación de la evidencia existe para que el
Delegado verifique una foto que el Funcionario subió. Aquí no hay foto que
verificar —la entrega se registra solo con marca, fecha y responsable (S9,
RN-23)— y quien confirma el punto es exactamente el mismo Delegado que revisa
las evidencias de su delegación (``Evidencia._verificar_delegado``). Su
confirmación *es* la aprobación: se escribe la constancia con estado
``aprobada``, el actor como validador y su fecha, más el registro inmutable en
``Validacion``. Sin esa constancia aprobada, ``Actividad.puntuables`` no
contaría la actividad y el punto no llegaría a la meta.

Fecha sin meta: la actividad se crea igual y simplemente no aporta cuando no hay
``MetaItem`` para el ítem en el período de la fecha de entrega, porque
``Actividad.puntuables`` lo exige. Por eso la confirmación no depende del cierre
de un período y no consume el cupo diario ni la ventana semanal (RN-19, REQ-20).

Doble conteo (RN-20, REQ-21): el vínculo único ``Inscripcion.actividad_derivada``
impide confirmar dos veces la misma inscripción, y la actividad derivada no se
edita ni se elimina por el flujo normal. Limitación conocida: un Funcionario
puede registrar a mano otra actividad con el mismo hecho, y el sistema no puede
detectarlo porque una actividad normal no declara que provino de un beneficio;
la revisión del Delegado y la auditoría son las que deben detectarlo.
"""

import struct
import zlib

from django.core.exceptions import PermissionDenied, ValidationError
from django.core.files.base import ContentFile
from django.db import transaction
from django.http import Http404
from django.utils import timezone

from actividades.models import Actividad, Evidencia, Validacion
from cuentas.models import Usuario
from cuentas.validadores import Rol
from indicadores.models import Item
from organizacion.models import RegistroAuditoria, registrar_auditoria

from .models import Inscripcion

#: Marca de origen de la auditoría; ``beneficios.entregas`` la usa para etiquetar
#: la fila del detalle sin presentarla como un cambio de estado.
ORIGEN_AUDITORIA = 'beneficios.confirmacion_puntaje'

#: ``Actividad.puntuables`` exige contacto y teléfono no vacíos porque una gestión
#: normal identifica a un vecino. El beneficio se identifica por su inscripción y
#: el teléfono del menor no se copia a ``actividades`` (se retiene y se elimina
#: con la inscripción, RN-16): se usa un valor de constancia, nunca un número real.
TELEFONO_CONSTANCIA = '000000000'
CONTACTO_CONSTANCIA = 'Inscripción {codigo}'
OBSERVACION_CONSTANCIA = (
    'Constancia de la confirmación del Delegado: no es una foto de la entrega.')

#: Motivos que el detalle muestra en lugar de un selector vacío (T4b).
MENSAJE_SIN_ASIGNACION_PUNTAJE = (
    'La inscripción no tiene un Funcionario asignado: sin asignación no hay cargo '
    'al que asignar el ítem del punto.')
MENSAJE_SIN_CARGO_PUNTAJE = (
    'El Funcionario asignado no tiene un cargo: no hay ítem que se le pueda '
    'confirmar.')
MENSAJE_SIN_ITEMS_PUNTAJE = (
    'No hay ítems activos del cargo «{cargo}» en la delegación «{delegacion}». '
    'El punto no se puede confirmar hasta que exista un ítem para ese cargo.')


def items_confirmables(inscripcion):
    """Único universo de ítems que el Delegado puede confirmar (S4, S7, RN-22).

    Debe estar activo y ser de la delegación y del cargo del Funcionario
    **asignado**, porque el punto lo acredita a él aunque otro registre la
    entrega. La pantalla ofrece exactamente este conjunto y el servicio valida
    contra él, así que un ítem que no se ofrece tampoco se acepta por URL directa.
    """
    funcionario = inscripcion.funcionario_asignado
    if funcionario is None or funcionario.cargo_id is None:
        return Item.objects.none()
    return Item.objects.filter(
        activo=True, delegacion_id=inscripcion.delegacion_id,
        cargo_id=funcionario.cargo_id).order_by('nombre', 'pk')


def motivo_sin_items(inscripcion):
    """Por qué el detalle no puede ofrecer el selector; ``None`` si hay ítems.

    Sin ítems válidos no se muestra un selector vacío: se explica el motivo, que
    es lo único que el Delegado puede corregir antes de confirmar el punto.
    """
    funcionario = inscripcion.funcionario_asignado
    if funcionario is None:
        return MENSAJE_SIN_ASIGNACION_PUNTAJE
    if funcionario.cargo_id is None:
        return MENSAJE_SIN_CARGO_PUNTAJE
    if items_confirmables(inscripcion).exists():
        return None
    return MENSAJE_SIN_ITEMS_PUNTAJE.format(
        cargo=funcionario.cargo, delegacion=inscripcion.delegacion)


def confirmar_puntaje(inscripcion, item, actor):
    """Confirma el punto de un beneficio entregado y deriva la actividad.

    Devuelve la ``Actividad`` creada. Todo ocurre en una transacción: si algo se
    rechaza no queda la actividad, ni la constancia, ni la confirmación en la
    inscripción, ni la auditoría.
    """
    with transaction.atomic():
        vigente = _vigente(actor)
        guardada = (Inscripcion.objects.select_for_update()
                    .select_related('delegacion', 'festividad',
                                    'funcionario_asignado')
                    .filter(pk=getattr(inscripcion, 'pk', None)).first())
        if guardada is None:
            raise Http404('La inscripción no existe.')
        if (vigente is None or not vigente.is_active or vigente.rol != Rol.DELEGADO
                or vigente.delegacion_id != guardada.delegacion_id):
            raise PermissionDenied(
                'Solo el Delegado de la delegación confirma el punto del beneficio.')
        if not guardada.tiene_entrega():
            raise ValidationError(
                'Solo se confirma el punto de un beneficio entregado.')
        if guardada.tiene_punto_confirmado():
            raise ValidationError(
                'El punto de esta inscripción ya fue confirmado.')
        funcionario = guardada.funcionario_asignado
        if funcionario is None:
            raise ValidationError('La inscripción no tiene un Funcionario asignado.')
        item = _item_del_asignado(item, guardada)
        # La fecha del hecho es la de la entrega, no la de la confirmación (RN-22).
        fecha = timezone.localtime(guardada.entregado_en).date()
        actividad = _derivar_actividad(guardada, item, funcionario, fecha)
        _aprobar_constancia(actividad, vigente)
        guardada.actividad_derivada = actividad
        guardada.punto_confirmado_por = vigente
        guardada.punto_confirmado_en = timezone.now()
        guardada.save(update_fields=[
            'actividad_derivada', 'punto_confirmado_por', 'punto_confirmado_en'])
        _registrar_confirmacion(guardada, actividad, item, fecha, actor=vigente)
        return actividad


def _vigente(actor):
    """Cuenta del actor releída de la base, nunca la de la sesión."""
    return (Usuario.objects.select_related('delegacion')
            .filter(pk=getattr(actor, 'pk', None)).first())


def _item_del_asignado(item, inscripcion):
    """El ítem confirmado debe estar entre los que la pantalla ofrece (S4, S7).

    Los rechazos conservan su mensaje propio —no existe, inactivo o ajeno al
    cargo y la delegación del asignado— aunque el conjunto válido se defina una
    sola vez en :func:`items_confirmables`.
    """
    elegido = Item.objects.filter(pk=getattr(item, 'pk', None)).first()
    if elegido is None:
        raise ValidationError('El ítem no existe.')
    if not elegido.activo:
        raise ValidationError('El ítem está inactivo.')
    if not items_confirmables(inscripcion).filter(pk=elegido.pk).exists():
        raise ValidationError(
            'El ítem no corresponde al cargo y delegación del funcionario asignado.')
    return elegido


def _derivar_actividad(inscripcion, item, funcionario, fecha):
    """Actividad del Funcionario asignado, fechada el día de la entrega (RN-22).

    ``Actividad.save()`` aplica las reglas vigentes del registro de actividades:
    el cargo y la delegación del ítem, y la fecha dentro de un período abierto.
    La actividad derivada de un beneficio está exceptuada de ese último requisito
    porque su aporte lo decide la confirmación y ``Actividad.puntuables`` ya
    exige una meta para la fecha: fuera de período queda como constancia y no
    suma. No pasa por el ingreso ni por el cupo diario (RN-19, REQ-20).
    """
    actividad = Actividad(
        funcionario=funcionario,
        item=item,
        fecha=fecha,
        descripcion=(f'Beneficio entregado: {inscripcion.festividad} · '
                     f'inscripción {inscripcion.codigo}'),
        contacto=CONTACTO_CONSTANCIA.format(codigo=inscripcion.codigo),
        telefono=TELEFONO_CONSTANCIA,
        origen=Actividad.Origen.BENEFICIO,
        # La confirmación del Delegado es la decisión de puntaje: se guarda como
        # si la hubiera revisado, que es lo que hizo al confirmarla (RN-14).
        tipo_confirmado='ejecucion',
        beneficiario_confirmado='otro',
        puntuar=True,
    )
    actividad.save()
    return actividad


def _aprobar_constancia(actividad, actor):
    """Constancia aprobada de la actividad derivada, sin foto que revisar (RN-23)."""
    ahora = timezone.now()
    evidencia = Evidencia(
        actividad=actividad,
        archivo=ContentFile(
            _png_constancia(), name=f'constancia-{actividad.codigo}.png'),
        estado=Evidencia.Estado.APROBADA,
        observacion=OBSERVACION_CONSTANCIA,
        validador=actor,
        validada_en=ahora,
    )
    evidencia.save()
    Validacion.objects.create(
        evidencia=evidencia, verificador=actor,
        resultado=Evidencia.Estado.APROBADA, observacion=OBSERVACION_CONSTANCIA)
    return evidencia


def _registrar_confirmacion(inscripcion, actividad, item, fecha, *, actor):
    """Auditoría de la confirmación con el mecanismo de T3b (RN-12).

    ``estado_anterior`` permite que el detalle de la inscripción muestre la fila
    como «Entregada → Puntaje confirmado». El detalle nunca guarda datos del menor.
    """
    registrar_auditoria(
        inscripcion, actor=actor, accion=RegistroAuditoria.Accion.MODIFICACION,
        detalle={
            'origen': ORIGEN_AUDITORIA,
            'campos': ['punto_confirmado_por', 'actividad_derivada'],
            'estado_anterior': Inscripcion.Estado.ENTREGADA,
            'actividad': actividad.codigo,
            'item': item.pk,
            'fecha_actividad': fecha.isoformat(),
        })


def _png_constancia():
    """PNG mínimo generado para la constancia: no hay foto de la entrega (RN-23).

    ``Evidencia.archivo`` es una imagen obligatoria y ``Actividad.puntuables``
    exige una evidencia aprobada. La constancia es la marca de que el Delegado
    confirmó el punto, no una prueba gráfica de la entrega; se genera aquí, sin
    depender de Pillow, como hace la carga de demostración.
    """
    def trozo(tipo, datos):
        cuerpo = tipo + datos
        return (struct.pack('>I', len(datos)) + cuerpo
                + struct.pack('>I', zlib.crc32(cuerpo) & 0xFFFFFFFF))

    filas = b''.join(b'\x00' + b'\xb0\xb4\xbb' * 16 for _ in range(16))
    return (b'\x89PNG\r\n\x1a\n'
            + trozo(b'IHDR', struct.pack('>IIBBBBB', 16, 16, 8, 2, 0, 0, 0))
            + trozo(b'IDAT', zlib.compress(filas))
            + trozo(b'IEND', b''))
