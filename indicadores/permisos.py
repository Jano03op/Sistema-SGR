"""Autorización por rol de las vistas de Indicadores (el menú oculta, la vista protege)."""
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.urls import reverse_lazy

from cuentas.validadores import Rol

GESTION = (Rol.ADMINISTRADOR, Rol.COORDINADOR)
CONSULTA = tuple(Rol.values)


class SoloRoles(LoginRequiredMixin, UserPassesTestMixin):
    """Anónimo -> login; usuario inactivo o de otro rol -> 403."""

    login_url = reverse_lazy("cuentas:login")
    roles_permitidos = ()

    def test_func(self):
        usuario = self.request.user
        return usuario.is_active and usuario.rol in self.roles_permitidos


def acotar_por_usuario(queryset, usuario, prefijo=""):
    """Delegado y Funcionario consultan solo lo de su delegación (y su cargo, el Funcionario)."""
    if usuario.rol == Rol.DELEGADO:
        return queryset.filter(**{f"{prefijo}delegacion_id": usuario.delegacion_id})
    if usuario.rol == Rol.FUNCIONARIO:
        return queryset.filter(**{f"{prefijo}delegacion_id": usuario.delegacion_id,
                                  f"{prefijo}cargo_id": usuario.cargo_id})
    return queryset
