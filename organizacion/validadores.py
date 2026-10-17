"""Regla compartida de nuevas asignaciones a catálogos activos."""
from django.core.exceptions import ValidationError
from django.db import router
from django.db.models import Q


def opciones_asignables(queryset, campo_activo, actual=None):
    return queryset.filter(Q(**{campo_activo: True}) | Q(pk=actual))


def validar_catalogos_activos(instancia, *, using=None, update_fields=None):
    using = using or instancia._state.db or router.db_for_write(type(instancia), instance=instancia)
    anteriores = {}
    if not instancia._state.adding:
        anteriores = (type(instancia)._base_manager.using(using).filter(pk=instancia.pk)
                      .values('cargo_id', 'delegacion_id').first() or {})
    errores = {}
    for nombre, activo, mensaje in (
        ('cargo', 'activo', 'No se puede asignar un cargo inactivo.'),
        ('delegacion', 'activa', 'No se puede asignar una delegación inactiva.'),
    ):
        campo = instancia._meta.get_field(nombre)
        if update_fields is not None and not {nombre, campo.attname}.intersection(update_fields):
            continue
        nuevo = getattr(instancia, campo.attname)
        if nuevo is None or anteriores.get(campo.attname) == nuevo:
            continue
        if campo.remote_field.model._base_manager.using(using).filter(
                pk=nuevo, **{activo: False}).exists():
            errores[nombre] = mensaje
    if errores:
        raise ValidationError(errores)
