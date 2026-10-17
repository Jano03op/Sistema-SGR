from django.shortcuts import render
from django.views.generic import ListView, CreateView, UpdateView, DeleteView
from .models import Periodo, Item, MetaItem
from django.urls import reverse_lazy
from django.http import HttpResponseRedirect
from django.contrib import messages
from django.core.exceptions import ValidationError
# Create your views here.

class ItemListView(ListView): 
    template_name='indicadores/item_list.html'
    model = Item
    context_object_name = 'items'

class ItemCreateView(CreateView):
    template_name='indicadores/item_form.html'
    model = Item
    fields = ['nombre','cargo','delegacion', 'activo']
    success_url = reverse_lazy('indicadores:item-list')

class ItemUpdateView(UpdateView):
    template_name='indicadores/item_form.html'
    model = Item
    fields = ['nombre','cargo','delegacion']
    success_url = reverse_lazy('indicadores:item-list')

class ItemDeleteView(DeleteView):
    # No borra: desactiva el ítem. La confirmación se hace en el listado.
    model = Item
    success_url = reverse_lazy('indicadores:item-list')
    http_method_names = ['post']

    def form_valid(self, form):
        item = self.get_object()
        item.desactivar()
        return HttpResponseRedirect(self.get_success_url())


class ItemActivarView(DeleteView):
    # Igual que la anterior, pero vuelve a activar el ítem.
    model = Item
    success_url = reverse_lazy('indicadores:item-list')
    http_method_names = ['post']

    def form_valid(self, form):
        item = self.get_object()
        item.activar()
        return HttpResponseRedirect(self.get_success_url())

class MetaItemListView(ListView):
    template_name='indicadores/metas.html'
    model = MetaItem
    context_object_name = 'metaitems'

class MetaItemCreateView(CreateView):
    template_name='indicadores/meta_form.html'
    model = MetaItem
    fields = ['item','periodo','objetivo','peso']
    success_url = reverse_lazy('indicadores:meta-list')

class MetaItemUpdateView(UpdateView):
    template_name='indicadores/meta_form.html'
    model = MetaItem
    fields = ['item','periodo','objetivo','peso']
    success_url = reverse_lazy('indicadores:meta-list')

class PeriodoListView(ListView):
    template_name = 'indicadores/periodos.html'
    model = Periodo
    context_object_name = 'periodos'

class PeriodoCreateView(CreateView):
    template_name = 'indicadores/periodo_form.html'
    model = Periodo
    fields = ['nombre', 'fecha_inicio', 'fecha_fin']
    success_url = reverse_lazy('indicadores:periodo-list')

class PeriodoUpdateView(UpdateView):
    template_name = 'indicadores/periodo_form.html'
    model = Periodo
    fields = ['nombre', 'fecha_inicio', 'fecha_fin']
    success_url = reverse_lazy('indicadores:periodo-list')


class PeriodoAbrirView(DeleteView):
    # No borra: abre el período. Si ya hay otro abierto, avisa y no cambia nada.
    model = Periodo
    success_url = reverse_lazy('indicadores:periodo-list')
    http_method_names = ['post']

    def form_valid(self, form):
        periodo = self.get_object()
        try:
            periodo.abrir()
        except ValidationError as e:
            messages.error(self.request, e.messages[0])
        return HttpResponseRedirect(self.get_success_url())


class PeriodoCerrarView(DeleteView):
    # No borra: cierra el período.
    model = Periodo
    success_url = reverse_lazy('indicadores:periodo-list')
    http_method_names = ['post']

    def form_valid(self, form):
        self.get_object().cerrar()
        return HttpResponseRedirect(self.get_success_url())
