"""Additive operational read model; never contributes to goal calculations."""
from datetime import timedelta

from django.core.exceptions import BadRequest
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.utils import timezone

from .lectura_tubo import listado_tubo, seleccion_cargo
from actividades.models import Solicitud
from cuentas.validadores import Rol

URGENCIAS = (('vencida', 'Vencida'), ('por_vencer', 'Por vencer · hoy a 7 días'),
             ('en_plazo', 'En plazo'), ('realizado', 'Realizado · sin alerta'))


def contexto(usuario, parametros):
    estado = parametros.get('solicitud_estado', '')
    urgencia = parametros.get('solicitud_urgencia', '')
    pagina = parametros.get('solicitud_pagina', '1')
    if (estado not in ('', *Solicitud.Estado.values)
            or urgencia not in ('', *dict(URGENCIAS))
            or not pagina.isascii() or not pagina.isdecimal()
            or len(pagina) > 9 or int(pagina) < 1):
        raise BadRequest('Filtro de solicitudes inválido.')
    globales = usuario.rol in (Rol.COORDINADOR, Rol.ADMINISTRADOR)
    cargo_id, _ = seleccion_cargo(usuario, parametros)
    base = listado_tubo(usuario, Solicitud, cargo_id)
    hoy = timezone.localdate()
    activas = ~Q(estado=Solicitud.Estado.REALIZADO)
    condiciones = {
        'vencida': activas & Q(fecha_limite__lt=hoy),
        'por_vencer': activas & Q(fecha_limite__gte=hoy, fecha_limite__lte=hoy + timedelta(days=7)),
        'en_plazo': activas & Q(fecha_limite__gt=hoy + timedelta(days=7)),
        'realizado': Q(estado=Solicitud.Estado.REALIZADO),
    }
    avisos = base.aggregate(**{clave: Count('pk', filter=condicion)
                               for clave, condicion in condiciones.items()})
    if estado:
        base = base.filter(estado=estado)
    if urgencia:
        base = base.filter(condiciones[urgencia])
    resultado = {'globales': globales, 'estado': estado, 'urgencia': urgencia,
                 'estados': Solicitud.Estado.choices, 'urgencias': URGENCIAS,
                 'avisos': avisos, 'total': base.count(),
                 'preservados': [(k, v) for k, valores in parametros.lists()
                                if k not in ('solicitud_estado', 'solicitud_urgencia', 'solicitud_pagina')
                                for v in valores]}
    if globales:
        # Only grouped scalar counts cross the global presentation boundary.
        conteos = dict(base.order_by().values_list('estado').annotate(n=Count('pk')))
        resultado['por_estado'] = [(etiqueta, conteos.get(valor, 0))
                                   for valor, etiqueta in Solicitud.Estado.choices]
        resultado['por_plazo'] = [(etiqueta, base.filter(condiciones[valor]).count())
                                  for valor, etiqueta in URGENCIAS]
    else:
        resultado['pagina'] = Paginator(base.select_related('funcionario', 'item__cargo').order_by('fecha_limite', 'pk'), 20).get_page(int(pagina))
    return resultado
