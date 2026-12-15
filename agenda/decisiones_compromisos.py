"""Clasificación canónica de la decisión de puntaje de compromisos realizados.

Compartida por el dashboard analítico del Delegado y El Tubo: ambos cuentan la
misma decisión explícita de ``Actividad.puntuar`` y nunca usan la foto o el
estado de la evidencia como sustituto del puntaje.
"""
from collections import Counter

from django.db.models import BooleanField, Case, Value, When

from actividades.models import Actividad, CorreccionActividad, Evidencia, Solicitud
from actividades.selectores_revision import revision_historica_pendiente

CATEGORIAS = ('aprobado', 'a_corregir', 'rechazado', 'por_decidir')
ORDEN_TUBO = ('aprobado', 'rechazado', 'por_decidir', 'a_corregir')
ETIQUETAS_TUBO = {
    'aprobado': 'Aprobados con puntos',
    'rechazado': 'Rechazados sin puntos',
    'por_decidir': 'Por decidir',
    'a_corregir': 'A corregir',
}
ESTADOS_CORRECCION_ACTIVA = ('solicitada', 'enviada')


def clasificar_decisiones(actividad_ids):
    """Clasifica actividades realizadas por su decisión de puntaje explícita.

    Devuelve ``conteos`` por categoría y ``entradas`` con la fecha documentada
    de cada caso (aprobación de evidencia en «por decidir»; solicitud en
    «a corregir») para calcular la espera del dashboard. La corrección activa
    (solicitada/enviada) conserva su precedencia sobre el puntaje.
    """
    ids = [pk for pk in actividad_ids if pk is not None]
    conteos = Counter({clave: 0 for clave in CATEGORIAS})
    entradas = {clave: [] for clave in CATEGORIAS}
    if not ids:
        return {'conteos': conteos, 'entradas': entradas}
    activas = {
        fila['actividad_id']: fila['solicitada_en']
        for fila in CorreccionActividad.objects.filter(
            actividad_id__in=ids, estado__in=ESTADOS_CORRECCION_ACTIVA)
        .values('actividad_id', 'solicitada_en')
    }
    historica = Case(When(revision_historica_pendiente(), then=Value(True)),
                     default=Value(False), output_field=BooleanField())
    filas = (Actividad.objects.filter(pk__in=ids).order_by().annotate(historica=historica)
             .values_list('pk', 'puntuar', 'historica', 'evidencia__estado',
                          'evidencia__validada_en'))
    for pk, puntuar, sin_confirmar, estado_evidencia, aprobada_en in filas.iterator():
        # La edad pendiente solo arranca en una aprobación documentada: la fecha de
        # una validación rechazada no es el inicio de la espera por puntaje.
        if estado_evidencia != Evidencia.Estado.APROBADA:
            aprobada_en = None
        if pk in activas:
            clave, entrada = 'a_corregir', activas[pk]
        elif puntuar is False:
            clave, entrada = 'rechazado', None
        elif puntuar is True and not sin_confirmar:
            clave, entrada = 'aprobado', None
        else:
            clave, entrada = 'por_decidir', aprobada_en
        conteos[clave] += 1
        entradas[clave].append(entrada)
    return {'conteos': conteos, 'entradas': entradas}


def decisiones_puntaje_tubo(compromisos, periodo):
    """Cuenta las decisiones de puntaje de los realizados del Tubo.

    ``compromisos`` ya está acotado al alcance del rol y a los filtros GET del
    Tubo. Se restringe a compromisos realizados con fecha límite en el período
    seleccionado; los pendientes y retirados quedan fuera.
    """
    if periodo is None:
        actividad_ids = []
    else:
        actividad_ids = list(compromisos.filter(
            estado=Solicitud.Estado.REALIZADO,
            fecha_limite__range=(periodo.fecha_inicio, periodo.fecha_fin),
            actividad_id__isnull=False,
        ).order_by().values_list('actividad_id', flat=True))
    conteos = clasificar_decisiones(actividad_ids)['conteos']
    categorias = [
        {'clave': clave, 'etiqueta': ETIQUETAS_TUBO[clave], 'total': conteos[clave]}
        for clave in ORDEN_TUBO
    ]
    return {'categorias': categorias, 'total': sum(c['total'] for c in categorias)}
