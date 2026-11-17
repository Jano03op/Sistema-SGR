"""Reportes agregados de una festividad (REQ-12, sección 3 «Reportes»).

El reporte responde con cifras, no con registros: inscritos, validados,
entregados, pendientes de entrega y anuladas de la festividad, desagregados por
delegación y por agrupación, más la distribución por rango de edad y por género.
Cada cifra se obtiene con el mismo criterio con que se filtrarían los registros, y
con una sola consulta agregada por desglose, así que no hay conteos aproximados
ni sumas hechas en la plantilla (REQ-12).

Definiciones, para que el número y su significado no se separen:

- **Inscritos**: inscripciones vigentes de la festividad. Una inscripción
  anulada no cuenta como inscrita ni como pendiente, y se informa aparte para
  que el total cuadre con lo que muestra el listado.
- **Validados**: inscripciones que ya pasaron por la validación. Como el estado
  avanza en un solo sentido (``inscrita`` → ``validada`` → ``entregada``), una
  entrega también está validada.
- **Entregados**: inscripciones con la entrega registrada.
- **Pendientes de entrega**: inscritas o validadas, es decir los inscritos que
  todavía no tienen entrega. Siempre es ``inscritos - entregados``.
- **Intentos de duplicado rechazados**: altas rechazadas porque el RUT ya estaba
  inscrito en la festividad, contadas por la delegación desde la que se
  intentaron (RN-01). No son inscripciones y no llevan datos del menor.

El reporte no expone RUT —ni completo ni enmascarado—, folio RSH, teléfono ni
nombre del menor: solo agregados (sección 3, recomendación sobre datos de
menores). El alcance lo fija la vista: Administración y Coordinación ven el
proceso completo, el Delegado solo su delegación.
"""

from django.db.models import Count, Q

from organizacion.models import Delegacion, OrganizacionComunitaria

from .models import Festividad, Inscripcion, IntentoDuplicado, RangoEdad

Estado = Inscripcion.Estado

#: Estados vigentes: la inscripción existe y no fue anulada.
ESTADOS_VIGENTES = (Estado.INSCRITA, Estado.VALIDADA, Estado.ENTREGADA)
ESTADOS_VALIDADOS = (Estado.VALIDADA, Estado.ENTREGADA)
ESTADOS_PENDIENTES = (Estado.INSCRITA, Estado.VALIDADA)

#: Contadores de cada fila del reporte, en el orden en que se muestran.
CAMPOS = ('inscritos', 'validados', 'entregados', 'pendientes', 'anuladas')


def festividad_seleccionada(valor):
    """Festividad pedida por parámetro o, sin él, la más reciente.

    Un identificador numérico se respeta aunque no exista: la pantalla queda sin
    cifras en vez de mostrar las de otra festividad. Un valor que no es un
    identificador —vacío o texto— no restringe y se resuelve a la más reciente.
    """
    valor = (valor or '').strip()
    if valor.isdigit():
        return Festividad.objects.filter(pk=int(valor)).first()
    return Festividad.objects.order_by('-anio', '-fecha_evento', '-pk').first()


def construir(festividad, *, delegacion_id=None):
    """Armado del reporte de una festividad, acotado a una delegación si se pide.

    ``delegacion_id`` filtra todos los desgloses y los totales: el Delegado
    recibe el de su delegación y Administración puede acotar el proceso completo.
    """
    if festividad is None:
        return _vacio()
    inscripciones = Inscripcion.objects.filter(festividad=festividad)
    intentos = IntentoDuplicado.objects.filter(festividad=festividad)
    if delegacion_id is not None:
        inscripciones = inscripciones.filter(delegacion_id=delegacion_id)
        intentos = intentos.filter(delegacion_id=delegacion_id)
    return {
        'festividad': festividad,
        'totales': _conteos(inscripciones),
        'intentos_totales': intentos.count(),
        'por_delegacion': _por_delegacion(inscripciones, intentos),
        'por_agrupacion': _por_agrupacion(inscripciones),
        'por_rango_edad': _por_rango_edad(inscripciones),
        'por_genero': _por_genero(inscripciones),
    }


def _vacio():
    """Reporte sin festividad: todas las cifras en cero y ningún desglose."""
    return {
        'festividad': None,
        'totales': dict.fromkeys(CAMPOS, 0),
        'intentos_totales': 0,
        'por_delegacion': [],
        'por_agrupacion': [],
        'por_rango_edad': [],
        'por_genero': [],
    }


def _anotaciones():
    """Los cinco contadores de una fila, definidos una sola vez.

    Los comparten los totales y cada desglose, así que un cambio de criterio no
    puede dejar el total y las filas contando cosas distintas.
    """
    return {
        'inscritos': Count('pk', filter=Q(estado__in=ESTADOS_VIGENTES)),
        'validados': Count('pk', filter=Q(estado__in=ESTADOS_VALIDADOS)),
        'entregados': Count('pk', filter=Q(estado=Estado.ENTREGADA)),
        'pendientes': Count('pk', filter=Q(estado__in=ESTADOS_PENDIENTES)),
        'anuladas': Count('pk', filter=Q(estado=Estado.ANULADA)),
    }


def _conteos(consulta):
    """Totales del alcance, en una sola consulta agregada."""
    return consulta.aggregate(**_anotaciones())


def _por_delegacion(inscripciones, intentos):
    """Una fila por delegación con inscripciones **o** con intentos rechazados.

    Una delegación que solo acumuló intentos aparece con sus contadores en cero:
    si no apareciera, el reporte ocultaría justamente el caso que se quiere
    detectar (doble postulación desde una delegación sin inscripciones).
    """
    filas = {fila['delegacion_id']: fila for fila in
             inscripciones.values('delegacion_id').annotate(**_anotaciones())
             .order_by()}
    rechazos = {fila['delegacion_id']: fila['total'] for fila in
                intentos.values('delegacion_id')
                .annotate(total=Count('pk')).order_by()}
    identificadores = set(filas) | set(rechazos)
    if not identificadores:
        return []
    delegaciones = Delegacion.objects.filter(pk__in=identificadores).in_bulk()
    resultado = []
    for pk in sorted(identificadores, key=lambda valor: delegaciones[valor].nombre):
        fila = filas.get(pk, {})
        resultado.append({
            'delegacion': delegaciones[pk],
            **{campo: fila.get(campo, 0) for campo in CAMPOS},
            'intentos': rechazos.get(pk, 0),
        })
    return resultado


def _por_agrupacion(inscripciones):
    """Una fila por agrupación que tenga inscripciones en el alcance."""
    filas = {fila['agrupacion_id']: fila for fila in
             inscripciones.values('agrupacion_id').annotate(**_anotaciones())
             .order_by()}
    if not filas:
        return []
    agrupaciones = OrganizacionComunitaria.objects.select_related('delegacion').filter(
        pk__in=filas).in_bulk()
    return [{'agrupacion': agrupaciones[pk],
             **{campo: filas[pk][campo] for campo in CAMPOS}}
            for pk in sorted(filas, key=lambda valor: agrupaciones[valor].nombre)]


def _por_rango_edad(inscripciones):
    """Distribución agregada por rango de edad; sin nombres ni RUT."""
    filas = {fila['rango_edad_id']: fila['total'] for fila in
             inscripciones.values('rango_edad_id')
             .annotate(total=Count('pk', filter=Q(estado__in=ESTADOS_VIGENTES)))
             .order_by()}
    if not filas:
        return []
    rangos = RangoEdad.objects.filter(pk__in=filas).in_bulk()
    return [{'rango_edad': rangos[pk], 'total': filas[pk]}
            for pk in sorted(filas, key=lambda valor: (rangos[valor].valor,
                                                       rangos[valor].nombre))]


def _por_genero(inscripciones):
    """Distribución agregada por género, con la etiqueta del catálogo."""
    etiquetas = dict(Inscripcion.Genero.choices)
    filas = {fila['genero']: fila['total'] for fila in
             inscripciones.values('genero')
             .annotate(total=Count('pk', filter=Q(estado__in=ESTADOS_VIGENTES)))
             .order_by()}
    return [{'genero': etiquetas.get(genero, genero), 'total': filas[genero]}
            for genero in Inscripcion.Genero.values if genero in filas]
