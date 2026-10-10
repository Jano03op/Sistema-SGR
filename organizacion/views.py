from django.shortcuts import render,get_object_or_404
from .models import Delegacion, Cargo
from django.views.generic import ListView, CreateView, UpdateView,DeleteView
from django.urls import reverse_lazy
from django.http import HttpResponseRedirect

# Create your views here. delegacion_list, delegacion_create, delegacion_update
class DelegacionListView(ListView):
    model=Delegacion
    template_name='organizacion/delegacion_list.html'
    context_object_name='delegaciones'

class DelegacionCreateView(CreateView):
    model=Delegacion
    template_name='organizacion/delegacion_form.html' 
    fields=['nombre','activa']
    success_url=reverse_lazy('organizacion:delegacion_list')

class DelegacionUpdateView(UpdateView):
    model=Delegacion
    template_name='organizacion/delegacion_form.html' 
    fields=['nombre']
    success_url=reverse_lazy('organizacion:delegacion_list')

class DelegacionDeleteView(DeleteView):
    model=Delegacion
    success_url=reverse_lazy('organizacion:delegacion_list')
    http_method_names=['post']
    def form_valid(self, form):
        delegacion2 = self.get_object()
        delegacion2.desactivar()
        return HttpResponseRedirect(self.get_success_url())


class DelegacionActivarView(DeleteView):
    model=Delegacion
    success_url=reverse_lazy('organizacion:delegacion_list')
    http_method_names=['post']
    def form_valid(self, form):
        delegacion2 = self.get_object()
        delegacion2.activar()
        return HttpResponseRedirect(self.get_success_url())

# crear vistas para el modelo Cargo (cargo_list, cargo_create, cargo_update)

class CargoListView(ListView):
    model=Cargo
    template_name='organizacion/cargo_list.html'
    context_object_name='cargos'


class CargoCreateView(CreateView):
    model=Cargo
    template_name='organizacion/cargo_form.html'
    fields=['nombre','descripcion','activo']
    success_url=reverse_lazy('organizacion:cargo_list')


class CargoUpdateView(UpdateView):
    # El estado (activo) no se edita aquí: se cambia con los botones Activar / Desactivar.
    model=Cargo
    template_name='organizacion/cargo_form.html'
    fields=['nombre','descripcion']
    success_url=reverse_lazy('organizacion:cargo_list')

class CargoDeleteView(DeleteView):
    # No borra: desactiva el cargo. La confirmación se hace en la pantalla de editar.
    model=Cargo
    success_url=reverse_lazy('organizacion:cargo_list')
    http_method_names=['post']

    def form_valid(self, form):
        cargo2 = self.get_object()
        cargo2.desactivar()
        return HttpResponseRedirect(self.get_success_url())

class CargoActivarView(DeleteView):
    # Igual que la anterior, pero vuelve a activar el cargo.
    model=Cargo
    success_url=reverse_lazy('organizacion:cargo_list')
    http_method_names=['post']

    def form_valid(self, form):
        cargo2 = self.get_object()
        cargo2.activar()
        return HttpResponseRedirect(self.get_success_url())
