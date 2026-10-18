"""CRUD de ítems, metas y períodos (rama de Joaquín) con autorización por rol."""
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.http import HttpResponseRedirect
from django.urls import reverse_lazy
from django.views.generic import CreateView, DeleteView, ListView, UpdateView

from .models import Item, MetaItem, Periodo
from .permisos import CONSULTA, GESTION, SoloRoles, acotar_por_usuario


# --------------------------------------------------------------------- Ítems
class ItemListView(SoloRoles, ListView):
    roles_permitidos = CONSULTA
    template_name = 'indicadores/item_list.html'
    model = Item
    context_object_name = 'items'
    paginate_by = 20

    def get_queryset(self):
        qs = super().get_queryset().select_related('cargo', 'delegacion').order_by('delegacion__nombre', 'cargo__nombre', 'nombre')
        return acotar_por_usuario(qs, self.request.user)


class ItemCreateView(SoloRoles, CreateView):
    roles_permitidos = GESTION
    template_name = 'indicadores/item_form.html'
    model = Item
    fields = ['nombre', 'cargo', 'delegacion', 'activo']
    success_url = reverse_lazy('indicadores:item-list')


class ItemUpdateView(SoloRoles, UpdateView):
    roles_permitidos = GESTION
    template_name = 'indicadores/item_form.html'
    model = Item
    fields = ['nombre', 'cargo', 'delegacion']
    success_url = reverse_lazy('indicadores:item-list')


class ItemDeleteView(SoloRoles, DeleteView):
    # No borra: desactiva el ítem. La confirmación se hace en el listado.
    roles_permitidos = GESTION
    model = Item
    success_url = reverse_lazy('indicadores:item-list')
    http_method_names = ['post']

    def form_valid(self, form):
        self.get_object().desactivar()
        return HttpResponseRedirect(self.get_success_url())


class ItemActivarView(SoloRoles, DeleteView):
    # Igual que la anterior, pero vuelve a activar el ítem.
    roles_permitidos = GESTION
    model = Item
    success_url = reverse_lazy('indicadores:item-list')
    http_method_names = ['post']

    def form_valid(self, form):
        item = self.get_object()
        try:
            item.activar()
        except ValidationError as error:
            messages.error(self.request, ' '.join(error.messages))
        return HttpResponseRedirect(self.get_success_url())


# --------------------------------------------------------------------- Metas
class MetaItemListView(SoloRoles, ListView):
    roles_permitidos = CONSULTA
    template_name = 'indicadores/metas.html'
    model = MetaItem
    context_object_name = 'metaitems'
    paginate_by = 20

    def get_queryset(self):
        qs = super().get_queryset().select_related('item__cargo', 'item__delegacion', 'periodo').order_by('-periodo__fecha_inicio', 'item__delegacion__nombre', 'item__cargo__nombre')
        return acotar_por_usuario(qs, self.request.user, prefijo='item__')


class MetaItemCreateView(SoloRoles, CreateView):
    roles_permitidos = GESTION
    template_name = 'indicadores/meta_form.html'
    model = MetaItem
    fields = ['item', 'periodo', 'objetivo', 'peso']
    success_url = reverse_lazy('indicadores:meta-list')


class MetaItemUpdateView(SoloRoles, UpdateView):
    roles_permitidos = GESTION
    template_name = 'indicadores/meta_form.html'
    model = MetaItem
    fields = ['item', 'periodo', 'objetivo', 'peso']
    success_url = reverse_lazy('indicadores:meta-list')


# ------------------------------------------------------------------- Períodos
class PeriodoListView(SoloRoles, ListView):
    roles_permitidos = GESTION
    template_name = 'indicadores/periodos.html'
    model = Periodo
    context_object_name = 'periodos'
    ordering = ['-fecha_inicio']
    paginate_by = 20


class PeriodoCreateView(SoloRoles, CreateView):
    roles_permitidos = GESTION
    template_name = 'indicadores/periodo_form.html'
    model = Periodo
    fields = ['nombre', 'fecha_inicio', 'fecha_fin']
    success_url = reverse_lazy('indicadores:periodo-list')


class PeriodoUpdateView(SoloRoles, UpdateView):
    roles_permitidos = GESTION
    template_name = 'indicadores/periodo_form.html'
    model = Periodo
    fields = ['nombre', 'fecha_inicio', 'fecha_fin']
    success_url = reverse_lazy('indicadores:periodo-list')


class PeriodoAbrirView(SoloRoles, DeleteView):
    # No borra: abre el período. Si ya hay otro abierto, avisa y no cambia nada.
    roles_permitidos = GESTION
    model = Periodo
    success_url = reverse_lazy('indicadores:periodo-list')
    http_method_names = ['post']

    def form_valid(self, form):
        try:
            self.get_object().abrir()
        except ValidationError as error:
            messages.error(self.request, error.messages[0])
        return HttpResponseRedirect(self.get_success_url())


class PeriodoCerrarView(SoloRoles, DeleteView):
    # No borra: cierra el período.
    roles_permitidos = GESTION
    model = Periodo
    success_url = reverse_lazy('indicadores:periodo-list')
    http_method_names = ['post']

    def form_valid(self, form):
        self.get_object().cerrar()
        return HttpResponseRedirect(self.get_success_url())
