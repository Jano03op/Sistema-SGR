"""Additive operational read model; never contributes to goal calculations."""
from datetime import date

from urllib.parse import urlencode

from django.core.exceptions import BadRequest
from django.core.paginator import Paginator
from django.db.models import Count, OuterRef, Q, Subquery
from django.utils import timezone

from .lectura_tubo import listado_tubo, seleccion_cargo
from actividades.models import Solicitud
from actividades.alertas import cargar_configuracion, cierre_fuera_de_plazo, condiciones_plazo
from cuentas.validadores import Rol

# «abiertas» es el término rápido de las tarjetas (S1): solo compromisos sin
# realizar, en el mismo parámetro GET de urgencia. No agrega condiciones propias:
# reutiliza el complemento de «realizado».
URGENCIAS = (('abiertas', 'Abiertas · sin realizar'), ('vencida', 'Vencida'),
             ('por_vencer', 'Por vencer · hoy a 7 días'), ('en_plazo', 'En plazo'),
             ('realizado', 'Realizado · sin alerta'))
RAPIDAS = ('abiertas', 'vencida', 'por_vencer', 'realizado')


def _fecha(valor):
    """Fecha ISO (AAAA-MM-DD) o None si viene vacía; cualquier otra cosa es inválida."""
    valor = (valor or '').strip()
    if not valor:
        return None
    try:
        if len(valor) == 10:
            return date.fromisoformat(valor)
    except ValueError:
        pass
    raise BadRequest('Fecha de solicitud inválida.')


def validar_filtros(usuario, parametros):
    """Validaciones sin consultas, también para parámetros de pestañas inactivas."""
    estado = parametros.get('solicitud_estado', '')
    urgencia = parametros.get('solicitud_urgencia', '')
    pagina = parametros.get('solicitud_pagina', '1')
    if (estado not in ('', *Solicitud.Estado.values)
            or urgencia not in ('', *dict(URGENCIAS))
            or not pagina.isascii() or not pagina.isdecimal()
            or len(pagina) > 9 or int(pagina) < 1):
        raise BadRequest('Filtro de solicitudes inválido.')
    globales = usuario.rol in (Rol.COORDINADOR, Rol.ADMINISTRADOR)
    busqueda = parametros.get('solicitud_busqueda', '').strip()
    territorio = parametros.get('solicitud_territorio', '').strip()
    area = parametros.get('solicitud_area', '').strip()
    origen = parametros.get('solicitud_origen', '')
    responsable = parametros.get('solicitud_funcionario', '')
    if origen not in ('', *Solicitud.Origen.values):
        raise BadRequest('Origen de solicitud inválido.')
    desde = _fecha(parametros.get('solicitud_desde', ''))
    hasta = _fecha(parametros.get('solicitud_hasta', ''))
    if desde and hasta and desde > hasta:
        raise BadRequest('Rango de fechas inválido.')
    if responsable and (not responsable.isascii() or not responsable.isdecimal()
                        or len(responsable) > 9):
        raise BadRequest('Responsable de solicitud inválido.')


def _url_urgencia(parametros, valor):
    """URL GET que fija o retira la urgencia rápida y reinicia la paginación."""
    pares = [(clave, item) for clave, valores in parametros.lists() for item in valores
             if clave not in ('solicitud_urgencia', 'solicitud_pagina')]
    if valor:
        pares.append(('solicitud_urgencia', valor))
    return f'?{urlencode(pares)}'


def contexto(usuario, parametros):
    validar_filtros(usuario, parametros)
    estado = parametros.get('solicitud_estado', '')
    urgencia = parametros.get('solicitud_urgencia', '')
    pagina = parametros.get('solicitud_pagina', '1')
    globales = usuario.rol in (Rol.COORDINADOR, Rol.ADMINISTRADOR)
    cargo_id, _ = seleccion_cargo(usuario, parametros)
    # S23d: los retirados abandonan el listado público del Tubo; siguen visibles
    # solo en «Mis compromisos», que usa otro alcance completo.
    base = listado_tubo(usuario, Solicitud, cargo_id).exclude(
        estado=Solicitud.Estado.RETIRADO)
    busqueda = parametros.get('solicitud_busqueda', '').strip()
    territorio = parametros.get('solicitud_territorio', '').strip()
    area = parametros.get('solicitud_area', '').strip()
    origen = parametros.get('solicitud_origen', '')
    responsable = parametros.get('solicitud_funcionario', '')
    funcionarios = None
    if not globales:
        from cuentas.models import Usuario
        funcionarios = Usuario.objects.filter(pk__in=base.values('funcionario_id')).order_by(
            'first_name', 'last_name', 'pk')
        if responsable and (not responsable.isascii() or not responsable.isdecimal()
                            or len(responsable) > 9):
            raise BadRequest('Responsable de solicitud inválido.')
        if responsable:
            permitido = funcionarios.filter(pk=int(responsable)).exists()
            # El propio Funcionario puede filtrarse a sí mismo aunque todavía no
            # tenga filas en su alcance: el resultado vacío es un cero legítimo.
            if not permitido and usuario.rol == Rol.FUNCIONARIO and int(responsable) == usuario.pk:
                permitido = True
            if not permitido:
                raise BadRequest('Responsable de solicitud inválido.')
    configuracion = cargar_configuracion()
    condiciones = condiciones_plazo(configuracion, hoy=timezone.localdate())
    urgencias = tuple((valor, f'Por vencer · hoy a {configuracion.dias_anticipacion} días'
                       if valor == 'por_vencer' else etiqueta) for valor, etiqueta in URGENCIAS)
    avisos = base.aggregate(**{clave: Count('pk', filter=condicion)
                               for clave, condicion in condiciones.items()})
    realizadas = avisos['realizado']
    if busqueda:
        # La búsqueda completa con la instantánea de la organización: es un dato
        # por registro y el alcance ya está aplicado sobre ``base``.
        coincidencias = (Q(descripcion__icontains=busqueda) | Q(contacto__icontains=busqueda)
                         | Q(telefono__icontains=busqueda)
                         | Q(organizacion_nombre__icontains=busqueda))
        nombre = Q()
        for palabra in busqueda.split():
            nombre &= (Q(funcionario__first_name__icontains=palabra)
                       | Q(funcionario__last_name__icontains=palabra))
        coincidencias |= nombre
        codigo = busqueda.upper().removeprefix('SOL-')
        if codigo.isascii() and codigo.isdecimal() and len(codigo) <= 18:
            coincidencias |= Q(pk=int(codigo))
        base = base.filter(coincidencias)
    if territorio:
        base = base.filter(territorio__icontains=territorio)
    if area:
        base = base.filter(area_persona__icontains=area)
    if origen:
        base = base.filter(origen=origen)
    if responsable:
        base = base.filter(funcionario_id=int(responsable))
    if estado:
        base = base.filter(estado=estado)
    desde = _fecha(parametros.get('solicitud_desde', ''))
    hasta = _fecha(parametros.get('solicitud_hasta', ''))
    if desde:
        base = base.filter(fecha_limite__gte=desde)
    if hasta:
        base = base.filter(fecha_limite__lte=hasta)
    if urgencia == 'abiertas':
        base = base.exclude(condiciones['realizado'])
    elif urgencia:
        base = base.filter(condiciones[urgencia])
    totales = base.aggregate(total=Count('pk'), abiertas=Count('pk', filter=~condiciones['realizado']))
    # S1: «En seguimiento» cuenta solo compromisos abiertos (sin realizar);
    # «total» conserva el resultado completo con los mismos filtros.
    secundarios = (1 if (desde or hasta) else 0) + sum(bool(valor) for valor in
                                                      (territorio, area, origen, responsable))
    if parametros.get('cargo'):
        secundarios += 1
    resultado = {'globales': globales, 'estado': estado, 'urgencia': urgencia,
                 'busqueda': busqueda, 'territorio': territorio, 'area': area, 'origen': origen,
                 'origenes': Solicitud.Origen.choices,
                 'desde': desde.isoformat() if desde else '', 'hasta': hasta.isoformat() if hasta else '',
                 # Retirado (S23d) queda fuera del seguimiento público: la opción
                 # del filtro no se ofrece para que no prometa resultados vacíos.
                 'estados': [opcion for opcion in Solicitud.Estado.choices
                             if opcion[0] != Solicitud.Estado.RETIRADO],
                 'urgencias': urgencias,
                 'configuracion': configuracion,
                 'avisos': avisos, 'realizadas': realizadas, **totales,
                 'secundarios': secundarios,
                 'rapidas': {valor: _url_urgencia(parametros, None if urgencia == valor else valor)
                             for valor in RAPIDAS},
                 'preservados': [(k, v) for k, valores in parametros.lists()
                                if k not in ('solicitud_estado', 'solicitud_urgencia', 'solicitud_pagina')
                                for v in valores]}
    if globales:
        # Only grouped scalar counts cross the global presentation boundary.
        conteos = dict(base.order_by().values_list('estado').annotate(n=Count('pk')))
        opciones = [opcion for opcion in Solicitud.Estado.choices
                    if opcion[0] != Solicitud.Estado.RETIRADO]
        resultado['por_estado'] = [(etiqueta, conteos.get(valor, 0))
                                   for valor, etiqueta in opciones]
        resultado['por_plazo'] = [(etiqueta, base.filter(condiciones[valor]).count())
                                  for valor, etiqueta in urgencias if valor != 'abiertas']
        # Filas de solo lectura: sin contacto, teléfono, territorio, fotos ni enlaces al detalle.
        filas = base.select_related('funcionario__delegacion', 'item__cargo').order_by('fecha_limite', 'pk')
        resultado['pagina'] = Paginator(filas, 20).get_page(int(pagina))
        for solicitud in resultado['pagina']:
            solicitud.configuracion_alertas = configuracion
    else:
        resultado.update(busqueda=busqueda, territorio=territorio, area=area,
                         origen=origen, funcionario=responsable,
                         funcionarios=funcionarios, origenes=Solicitud.Origen.choices)
        from actividades.solicitudes import MovimientoSolicitud
        movimientos = MovimientoSolicitud.objects.filter(solicitud_id=OuterRef('pk'))
        if usuario.rol != Rol.DELEGADO:
            # El listado del equipo no habilita lectura de avances privados.
            movimientos = movimientos.filter(solicitud__funcionario_id=usuario.pk)
        movimientos = movimientos.order_by('-creada_en', '-pk')
        base = base.annotate(
            ultimo_avance=Subquery(movimientos.values('detalle')[:1]),
            ultimo_avance_fecha=Subquery(movimientos.values('creada_en')[:1]))
        filas = base.select_related('funcionario', 'item__cargo', 'actividad').order_by('fecha_limite', 'pk')
        resultado['pagina'] = Paginator(filas, 20).get_page(int(pagina))
        for solicitud in resultado['pagina']:
            solicitud.configuracion_alertas = configuracion
            # Misma visibilidad que el acceso al detalle, no la consulta de equipo.
            solicitud.cierre_fuera_de_plazo = (
                (usuario.rol == Rol.DELEGADO or solicitud.funcionario_id == usuario.pk)
                and cierre_fuera_de_plazo(solicitud)
            )
    from .decisiones_compromisos import decisiones_puntaje_tubo
    from .selectores import periodo_consulta
    resultado['decisiones_puntaje'] = decisiones_puntaje_tubo(
        base, periodo_consulta(parametros))
    return resultado
