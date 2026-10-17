from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from cuentas.permisos import es_administrador
from .models import Delegacion, Cargo
from django.views.generic import ListView, CreateView, UpdateView,DeleteView
from django.urls import reverse_lazy
from django.http import HttpResponseRedirect

class AdministradorOrganizacionMixin(LoginRequiredMixin, UserPassesTestMixin):
    """Authorize before resolving catalog objects or processing forms."""

    def test_func(self):
        return es_administrador(self.request.user)

class DelegacionListView(AdministradorOrganizacionMixin, ListView):
    model=Delegacion
    template_name='organizacion/delegacion_list.html'
    context_object_name='delegaciones'

class DelegacionCreateView(AdministradorOrganizacionMixin, CreateView):
    model=Delegacion
    template_name='organizacion/delegacion_form.html'
    fields=['nombre','activa']
    success_url=reverse_lazy('organizacion:delegacion_list')

class DelegacionUpdateView(AdministradorOrganizacionMixin, UpdateView):
    model=Delegacion
    template_name='organizacion/delegacion_form.html'
    fields=['nombre']
    success_url=reverse_lazy('organizacion:delegacion_list')

class DelegacionDeleteView(AdministradorOrganizacionMixin, DeleteView):
    model=Delegacion
    success_url=reverse_lazy('organizacion:delegacion_list')
    http_method_names=['post']
    def form_valid(self, form):
        delegacion2 = self.get_object()
        delegacion2.desactivar()
        return HttpResponseRedirect(self.get_success_url())


class DelegacionActivarView(AdministradorOrganizacionMixin, DeleteView):
    model=Delegacion
    success_url=reverse_lazy('organizacion:delegacion_list')
    http_method_names=['post']
    def form_valid(self, form):
        delegacion2 = self.get_object()
        delegacion2.activar()
        return HttpResponseRedirect(self.get_success_url())

# crear vistas para el modelo Cargo (cargo_list, cargo_create, cargo_update)

class CargoListView(AdministradorOrganizacionMixin, ListView):
    model=Cargo
    template_name='organizacion/cargo_list.html'
    context_object_name='cargos'


class CargoCreateView(AdministradorOrganizacionMixin, CreateView):
    model=Cargo
    template_name='organizacion/cargo_form.html'
    fields=['nombre','descripcion','activo']
    success_url=reverse_lazy('organizacion:cargo_list')


class CargoUpdateView(AdministradorOrganizacionMixin, UpdateView):
    # El estado (activo) no se edita aquí: se cambia con los botones Activar / Desactivar.
    model=Cargo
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
        return HttpResponseRedirect(self.get_success_url())

class CargoActivarView(AdministradorOrganizacionMixin, DeleteView):
    # Igual que la anterior, pero vuelve a activar el cargo.
    model=Cargo
    success_url=reverse_lazy('organizacion:cargo_list')
    http_method_names=['post']

    def form_valid(self, form):
        cargo2 = self.get_object()
        cargo2.activar()
        return HttpResponseRedirect(self.get_success_url())
