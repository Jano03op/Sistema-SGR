from django.contrib import admin

from .models import Aviso, ConfirmacionMetas, DatosActividad


@admin.register(Aviso)
class AvisoAdmin(admin.ModelAdmin):
    list_display = ("creado", "destinatario", "tipo", "mensaje", "leido")
    list_filter = ("tipo", "leido")


@admin.register(ConfirmacionMetas)
class ConfirmacionMetasAdmin(admin.ModelAdmin):
    list_display = ("funcionario", "periodo", "confirmado_en")


@admin.register(DatosActividad)
class DatosActividadAdmin(admin.ModelAdmin):
    list_display = ("actividad", "desactivada")
