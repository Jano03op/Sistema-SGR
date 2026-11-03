"""Barrera HTTP adicional; no sustituye autorización de dominio ni alcance."""
from django.core.exceptions import PermissionDenied

from .grupos import tiene_capacidad


class CapacidadPerfilMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        return self.get_response(request)

    def process_view(self, request, view_func, view_args, view_kwargs):
        if not request.user.is_authenticated:
            return None
        match = request.resolver_match
        espacio, nombre = match.namespace, match.url_name or ""
        capacidad = None
        if espacio == "cuentas":
            if nombre == "inicio":
                capacidad = "tableros"
            elif nombre.startswith("usuario"):
                capacidad = "usuarios"
            elif nombre.startswith("delegados_"):
                capacidad = "delegados"
            elif nombre.startswith("funcionarios_"):
                capacidad = "funcionarios"
        elif espacio == "organizacion":
            if nombre.startswith("felicitacion_reclamo_"):
                capacidad = "felicitaciones_creacion" if nombre == "felicitacion_reclamo_create" else "felicitaciones_lectura"
            elif nombre.startswith("delegacion_"):
                capacidad = "delegaciones"
            elif nombre.startswith("cargo_"):
                capacidad = "cargos"
            elif nombre.startswith("regla_alerta_"):
                capacidad = "alertas"
            elif nombre.startswith("comunitaria_"):
                capacidad = "comunitarias"
        elif espacio == "indicadores":
            capacidad = "periodos" if nombre == "periodos" else "indicadores"
        elif espacio == "actividades":
            capacidad = "actividades"
        elif espacio == "agenda":
            capacidad = "tableros"
        if capacidad and not tiene_capacidad(request.user, capacidad):
            raise PermissionDenied("El perfil no tiene permiso para esta operación.")
        return None
