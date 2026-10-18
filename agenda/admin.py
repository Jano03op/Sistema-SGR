from django.contrib import admin

from .models import Aviso, ConfirmacionMetas, DatosActividad, ParametroSistema


@admin.register(Aviso)
class AvisoAdmin(admin.ModelAdmin):
    list_display = ("destinatario", "tipo", "mensaje", "creado", "leido")
    list_filter = ("tipo", "leido")


@admin.register(ConfirmacionMetas)
class ConfirmacionMetasAdmin(admin.ModelAdmin):
    list_display = ("funcionario", "periodo", "confirmado_en")
    list_filter = ("periodo",)


@admin.register(DatosActividad)
class DatosActividadAdmin(admin.ModelAdmin):
    list_display = ("actividad", "creada_por", "iniciada", "desactivada")
    list_filter = ("iniciada", "desactivada")


@admin.register(ParametroSistema)
class ParametroAdmin(admin.ModelAdmin):
    list_display = ("clave", "valor", "descripcion")
