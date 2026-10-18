from django.contrib import admin

from .models import Actividad, Evidencia, Validacion

# Register your models here.


@admin.register(Actividad)
class ActividadAdmin(admin.ModelAdmin):
    list_display = ("codigo", "funcionario", "item", "fecha", "ingresa_agenda")
    list_filter = ("ingresa_agenda", "item__delegacion", "item__cargo")
    search_fields = ("codigo", "descripcion", "funcionario__first_name", "funcionario__last_name", "funcionario__email")
    readonly_fields = ("codigo",)


@admin.register(Evidencia)
class EvidenciaAdmin(admin.ModelAdmin):
    list_display = ("actividad", "estado", "validador", "subida_en")
    list_filter = ("estado",)


@admin.register(Validacion)
class ValidacionAdmin(admin.ModelAdmin):
    list_display = ("evidencia", "verificador", "resultado", "registrada_en")
    list_filter = ("resultado",)

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
