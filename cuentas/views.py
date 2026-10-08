from functools import wraps

from django.contrib.auth import SESSION_KEY
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView, LogoutView
from django.http import HttpResponseForbidden
from django.shortcuts import render
from django.urls import reverse_lazy

from .formularios import FormularioDeAcceso
from .validadores import Rol


class VistaDeAcceso(LoginView):
    template_name = "cuentas/login.html"
    authentication_form = FormularioDeAcceso
    next_page = reverse_lazy("cuentas:inicio")

    def form_valid(self, form):
        # Django rota la sesión anónima, pero no un reingreso de la misma cuenta.
        self.request.session.cycle_key()
        return super().form_valid(form)


class VistaDeSalida(LogoutView):
    next_page = reverse_lazy("cuentas:login")


def limpiar_sesion_invalida(vista):
    @wraps(vista)
    def resolver(request, *args, **kwargs):
        # El backend devuelve AnonymousUser para una cuenta inactiva sin vaciar
        # necesariamente su sesión. El inicio protegido elimina ese residuo.
        if not request.user.is_authenticated and SESSION_KEY in request.session:
            request.session.flush()
        return vista(request, *args, **kwargs)
    return resolver


@limpiar_sesion_invalida
@login_required(login_url="cuentas:login")
def inicio(request):
    """Mostrar el inicio del rol persistido, sin conceder permisos operativos."""
    plantillas = {
        Rol.SUPERADMIN: "cuentas/home_superadmin.html",
        Rol.COORDINADOR: "cuentas/home_coordinador.html",
        Rol.DELEGADO: "cuentas/home_delegado.html",
        Rol.FUNCIONARIO: "cuentas/home_funcionario.html",
    }
    plantilla = plantillas.get(request.user.rol)
    if plantilla is None:
        return HttpResponseForbidden("La cuenta no tiene un rol válido.")
    return render(request, plantilla)
