from datetime import datetime

from django.utils.http import url_has_allowed_host_and_scheme


def destino_seguro(request, por_defecto):
    destino = request.POST.get("next") or request.GET.get("next") or ""
    if destino and url_has_allowed_host_and_scheme(
        destino, allowed_hosts={request.get_host()}, require_https=request.is_secure()
    ):
        return destino
    return por_defecto


def fecha_desde_texto(texto):
    try:
        return datetime.strptime((texto or "").strip(), "%Y-%m-%d").date()
    except ValueError:
        return None


def entero(valor, por_defecto=0):
    try:
        return int(str(valor).strip())
    except (TypeError, ValueError):
        return por_defecto
