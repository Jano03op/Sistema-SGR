from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from cuentas.permisos import es_administrador
from cuentas.models import Usuario
from cuentas.validadores import Rol
from cuentas.servicios import _identidad_serializada
from django.core.exceptions import PermissionDenied
from .models import Delegacion, Cargo
from django.views.generic import ListView, CreateView, UpdateView,DeleteView
from django.urls import reverse_lazy
from django.http import HttpResponseRedirect
from django.contrib import messages
from django.contrib.messages.views import SuccessMessageMixin

class AdministradorOrganizacionMixin(LoginRequiredMixin, UserPassesTestMixin):
    """Authorize before resolving catalog objects or processing forms."""

    def test_func(self):
        return es_administrador(self.request.user)

class GestionDelegacionMixin(AdministradorOrganizacionMixin):
    """Autorizar cada entrada y volver a comprobar dentro del bloqueo de escritura."""

    def test_func(self):
        actor = Usuario.objects.filter(pk=self.request.user.pk).first()
        return bool(actor and actor.is_active and actor.rol in (Rol.ADMINISTRADOR, Rol.COORDINADOR))

    def dispatch(self, request, *args, **kwargs):
        if request.method == 'POST' and request.user.is_authenticated:
            with _identidad_serializada(request.user) as vigente:
                if not vigente.is_active or vigente.rol not in (Rol.ADMINISTRADOR, Rol.COORDINADOR):
                    raise PermissionDenied("La cuenta no está autorizada.")
                return super().dispatch(request, *args, **kwargs)
        return super().dispatch(request, *args, **kwargs)


class DelegacionListView(GestionDelegacionMixin, ListView):
    model=Delegacion
    template_name='organizacion/delegacion_list.html'
    context_object_name='delegaciones'

class DelegacionCreateView(GestionDelegacionMixin, SuccessMessageMixin, CreateView):
    model=Delegacion
    success_message = 'Delegación «%(nombre)s» creada correctamente.'
    template_name='organizacion/delegacion_form.html'
    fields=['nombre','activa']
    success_url=reverse_lazy('organizacion:delegacion_list')

class DelegacionUpdateView(GestionDelegacionMixin, SuccessMessageMixin, UpdateView):
    model=Delegacion
    success_message = 'Delegación «%(nombre)s» actualizada correctamente.'
    template_name='organizacion/delegacion_form.html'
    fields=['nombre']
    success_url=reverse_lazy('organizacion:delegacion_list')

class DelegacionDeleteView(GestionDelegacionMixin, DeleteView):
    model=Delegacion
    success_url=reverse_lazy('organizacion:delegacion_list')
    http_method_names=['post']
    def form_valid(self, form):
        delegacion2 = self.get_object()
        delegacion2.desactivar()
        messages.success(self.request, f'Delegación «{delegacion2.nombre}» desactivada.')
        return HttpResponseRedirect(self.get_success_url())


class DelegacionActivarView(GestionDelegacionMixin, DeleteView):
    model=Delegacion
    success_url=reverse_lazy('organizacion:delegacion_list')
    http_method_names=['post']
    def form_valid(self, form):
        delegacion2 = self.get_object()
        delegacion2.activar()
        messages.success(self.request, f'Delegación «{delegacion2.nombre}» activada.')
        return HttpResponseRedirect(self.get_success_url())

# crear vistas para el modelo Cargo (cargo_list, cargo_create, cargo_update)

class CargoListView(AdministradorOrganizacionMixin, ListView):
    model=Cargo
    template_name='organizacion/cargo_list.html'
    context_object_name='cargos'


class CargoCreateView(AdministradorOrganizacionMixin, SuccessMessageMixin, CreateView):
    model=Cargo
    success_message = 'Cargo «%(nombre)s» creada correctamente.'
    template_name='organizacion/cargo_form.html'
    fields=['nombre','descripcion','activo']
    success_url=reverse_lazy('organizacion:cargo_list')


class CargoUpdateView(AdministradorOrganizacionMixin, SuccessMessageMixin, UpdateView):
    # El estado (activo) no se edita aquí: se cambia con los botones Activar / Desactivar.
    model=Cargo
    success_message = 'Cargo «%(nombre)s» actualizado correctamente.'
    template_name='organizacion/cargo_form.html'
    fields=['nombre','descripcion']
    success_url=reverse_lazy('organizacion:cargo_list')

class CargoDeleteView(AdministradorOrganizacionMixin, DeleteView):
    # No borra: desactiva el cargo. La confirmación se hace en la pantalla de editar.
    model=Cargo
    success_url=reverse_lazy('organizacion:cargo_list')
    http_method_names=['post']

    def form_valid(self, form):
        cargo2 = self.get_object()
        cargo2.desactivar()
        messages.success(self.request, f'Cargo «{cargo2.nombre}» desactivado.')
        return HttpResponseRedirect(self.get_success_url())

class CargoActivarView(AdministradorOrganizacionMixin, DeleteView):
    # Igual que la anterior, pero vuelve a activar el cargo.
    model=Cargo
    success_url=reverse_lazy('organizacion:cargo_list')
    http_method_names=['post']

    def form_valid(self, form):
        cargo2 = self.get_object()
        cargo2.activar()
        messages.success(self.request, f'Cargo «{cargo2.nombre}» activado.')
        return HttpResponseRedirect(self.get_success_url())
