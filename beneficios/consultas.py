"""Consulta del listado de inscripciones: filtros combinables y búsqueda (REQ-10, REQ-11).

Los filtros son festividad, delegación, estado y rango de edad, y se combinan
con la búsqueda por RUT normalizado o por nombre del menor. Un valor que no es
una opción reconocida —por ejemplo ``?estado=basura`` o ``?festividad=abc``— se
descarta y no restringe: la pantalla responde igual y no devuelve datos de un
filtro que no existe. Un identificador numérico que no corresponde a ningún
registro sí filtra, así que la pantalla queda sin resultados en vez de mostrar
los de otra festividad o delegación.
"""

from django.core.exceptions import ValidationError
from django.db.models import Q

from cuentas.validadores import Rol
from organizacion.models import Delegacion, Persona
from organizacion.personas import normalizar_busqueda
from organizacion.validadores import normalizar_rut

from .models import Festividad, Inscripcion, RangoEdad

#: Parámetros del listado; el orden es el del formulario de filtros.
CAMPOS = ('q', 'festividad', 'delegacion', 'estado', 'rango_edad')


def leer_filtros(parametros):
    """Valores recibidos, normalizados como texto, para conservarlos en el formulario."""
    return {campo: (parametros.get(campo) or '').strip() for campo in CAMPOS}


def hay_filtros(filtros):
    """True si al menos un valor es un filtro reconocido y, por tanto, restringe.

    Un valor inválido no se informa como filtro aplicado: se conserva en el
    formulario para que el usuario lo corrija, pero no restringe los resultados.
    """
    return bool(filtros['q']
                or filtros['estado'] in Inscripcion.Estado.values
                or _identificador(filtros['festividad']) is not None
                or _identificador(filtros['delegacion']) is not None
                or _identificador(filtros['rango_edad']) is not None)


def filtrar(consulta, filtros):
    """Aplica los filtros reconocidos sobre la consulta ya acotada al alcance."""
    festividad = _identificador(filtros['festividad'])
    if festividad is not None:
        consulta = consulta.filter(festividad_id=festividad)
    delegacion = _identificador(filtros['delegacion'])
    if delegacion is not None:
        consulta = consulta.filter(delegacion_id=delegacion)
    if filtros['estado'] in Inscripcion.Estado.values:
        consulta = consulta.filter(estado=filtros['estado'])
    rango_edad = _identificador(filtros['rango_edad'])
    if rango_edad is not None:
        consulta = consulta.filter(rango_edad_id=rango_edad)
    if filtros['q']:
        consulta = consulta.filter(busqueda_de(filtros['q'], consulta))
    return consulta


def busqueda_de(texto, consulta):
    """Búsqueda por RUT normalizado o por nombre del menor, sin tildes ni mayúsculas.

    El RUT se compara en su forma canónica, así que ``12.345.678-5`` y
    ``12345678-5`` encuentran la misma inscripción. Un texto que no es un RUT
    válido no descarta la búsqueda: se intenta como nombre, porque el funcionario
    puede recordar solo parte del nombre del menor. Los nombres se comparan
    dentro del alcance visible, no en todo el maestro de personas.
    """
    busqueda = Q()
    try:
        rut = normalizar_rut(texto)
    except ValidationError:
        rut = ''
    if rut:
        busqueda |= Q(persona__rut=rut)
    termino = normalizar_busqueda(texto)
    if termino:
        personas = Persona.objects.filter(pk__in=consulta.values('persona_id'))
        busqueda |= Q(persona_id__in=[
            pk for pk, nombre in personas.values_list('pk', 'nombre')
            if termino in normalizar_busqueda(nombre)])
    return busqueda


def opciones(actor):
    """Opciones de los filtros, acotadas al alcance del actor (REQ-13).

    El Delegado y el Funcionario solo pueden filtrar por su propia delegación:
    ofrecer las demás sería mostrar un alcance que no tienen.
    """
    delegaciones = Delegacion.objects.all()
    if actor.rol in (Rol.DELEGADO, Rol.FUNCIONARIO):
        delegaciones = delegaciones.filter(pk=actor.delegacion_id)
    return {
        'festividades': Festividad.objects.order_by('-anio', 'nombre'),
        'delegaciones': delegaciones.order_by('nombre'),
        'estados': Inscripcion.Estado.choices,
        'rangos': RangoEdad.objects.all(),
    }


def _identificador(valor):
    """Entero del parámetro, o ``None`` si el valor no es un identificador."""
    return int(valor) if valor.isdigit() else None
