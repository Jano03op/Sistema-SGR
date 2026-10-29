"""Persistencia del ingreso sin duplicar los servicios del Tubo."""
from django.db import transaction

from . import gestion_solicitudes as gestion
from .models import Evidencia


@transaction.atomic
def guardar_ingreso(usuario, formulario):
    if formulario.es_futura:
        solicitud = gestion.registrar(usuario, formulario.destino.save(commit=False))
        if formulario.cleaned_data.get("foto"):
            solicitud = gestion.enviar_foto(
                usuario, solicitud.pk, solicitud.revision, formulario.cleaned_data["foto"])
        return solicitud
    from .calendario import validar_carga_original
    from .cupos import admitir
    validar_carga_original(formulario.destino.cleaned_data["fecha"])
    with admitir(formulario.funcionario.pk):
        actividad = formulario.destino.save()
        if formulario.cleaned_data.get("foto"):
            Evidencia.objects.create(actividad=actividad, archivo=formulario.cleaned_data["foto"])
        return actividad
