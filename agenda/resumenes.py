"""Enriquecimiento exclusivo de las páginas globales; sin cambiar el cálculo."""
from collections import defaultdict
from urllib.parse import urlencode

from django.core.exceptions import BadRequest
from django.db.models import Count

from actividades.models import Actividad, Evidencia
from . import selectores
from .cumplimiento import calcular_filas, total_filas
from .reconocimientos_selectores import ajuste_de_conteos, conteos_por_grupo

CAMPOS_DELEGACION = [('nombre', 'Nombre'), ('cumplimiento', 'Cumplimiento de la delegación'),
                     ('funcionarios', 'Funcionarios activos'), ('total', 'Actividades'),
                     ('pendientes', 'En revisión')]
CAMPOS_PERSONA = [('nombre', 'Nombre'), ('cargo', 'Cargo'),
                  ('cumplimiento_cargo', 'Cumplimiento del cargo'), ('total', 'Actividades'),
                  ('aprobadas', 'Aprobadas'), ('pendientes', 'En revisión'),
                  ('rechazadas', 'Rechazadas'), ('sin_evidencia', 'Sin evidencia')]
ESTADOS = {Evidencia.Estado.APROBADA: 'aprobadas', Evidencia.Estado.PENDIENTE: 'pendientes',
           Evidencia.Estado.RECHAZADA: 'rechazadas', None: 'sin_evidencia'}


def vacios():
    return dict.fromkeys(['total', *ESTADOS.values()], 0)


def contexto(periodo, parametros, delegacion_id=None):
    campos = CAMPOS_PERSONA if delegacion_id is not None else CAMPOS_DELEGACION
    orden = parametros.get('orden', 'nombre')
    direccion = parametros.get('direccion', 'asc')
    if orden not in dict(campos) or direccion not in ('asc', 'desc'):
        raise BadRequest('Orden inválido.')
    resumen = selectores.resumen_global(periodo, delegacion_id)
    personal = list(selectores.personal_activo(delegacion_id).values(
        'pk', 'delegacion_id', 'cargo_id', 'first_name', 'last_name', 'cargo__nombre'))
    cumplimiento_cargos = {}
    reconocimientos = {}
    if delegacion_id is not None:
        # Reutilizar el cálculo canónico por ID, sin asociar nombres homónimos
        # ni depender del orden implícito de dos consultas independientes.
        metas = selectores.pautas(periodo, delegacion_id)
        avances = selectores.avances_cargo(delegacion_id, periodo)
        for persona in personal:
            grupo = (persona['delegacion_id'], persona['cargo_id'])
            if grupo not in cumplimiento_cargos:
                cumplimiento_cargos[grupo] = total_filas(calcular_filas(
                    metas.get(grupo, []), avances.get(grupo, {})))
        # El ajuste individual usa el mismo lote agregado que el tablero: una consulta.
        reconocimientos = conteos_por_grupo(
            [(persona['pk'], persona['delegacion_id']) for persona in personal], periodo)
    por_persona = defaultdict(vacios)
    actividades = selectores.en_periodo(Actividad.objects.filter(
        funcionario_id__in=[p['pk'] for p in personal]), periodo)
    for fila in actividades.values('funcionario_id', 'evidencia__estado').annotate(n=Count('pk')):
        conteos = por_persona[fila['funcionario_id']]
        conteos['total'] += fila['n']
        conteos[ESTADOS[fila['evidencia__estado']]] += fila['n']
    zonas = {z['delegacion'].pk: z for z in resumen}
    for zona in resumen:
        zona['conteos'] = vacios()
        zona.update(pk=zona['delegacion'].pk, nombre=zona['delegacion'].nombre,
                    cumplimiento=zona['total'], funcionarios=zona['numero'])
    empleados = []
    for persona in personal:
        zona = zonas[persona['delegacion_id']]
        conteos = por_persona[persona['pk']]
        for clave, valor in conteos.items():
            zona['conteos'][clave] += valor
        if delegacion_id is not None:
            cargo = persona['cargo__nombre'] or 'Sin cargo'
            cumplimiento = cumplimiento_cargos[(persona['delegacion_id'], persona['cargo_id'])]
            empleados.append(dict(pk=persona['pk'], nombre=(persona['first_name'] + ' ' + persona['last_name']).strip(),
                                  cargo=cargo, cumplimiento_cargo=cumplimiento,
                                  reconocimiento=ajuste_de_conteos(cumplimiento, reconocimientos[
                                      (persona['pk'], persona['delegacion_id'])]),
                                  **conteos))
    filas = empleados if delegacion_id is not None else resumen

    def valor(fila):
        dato = fila['conteos'][orden] if delegacion_id is None and orden in ('total', 'pendientes') else fila[orden]
        return dato.casefold() if isinstance(dato, str) else dato

    filas.sort(key=lambda fila: fila['pk'])
    filas.sort(key=valor, reverse=direccion == 'desc')
    consulta = urlencode({'periodo': periodo.pk} if periodo else {})
    return {'resumen': resumen, 'empleados': empleados, 'orden': orden, 'direccion': direccion,
            'campos_orden': campos, 'orden_periodo': True, 'consulta_periodo': consulta}
