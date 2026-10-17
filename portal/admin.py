from django.contrib import admin

from .models import Actividad, Aviso, CompromisoTrimestral, ParametroSistema


@admin.register(Actividad)
class ActividadAdmin(admin.ModelAdmin):
    list_display = ("codigo", "funcionario", "item", "fecha", "estado", "verificada", "ingreso_al_tubo", "activa")
    list_filter = ("estado", "verificada", "ingreso_al_tubo", "activa", "periodo")
    search_fields = ("codigo", "actividad", "funcionario__first_name", "funcionario__last_name", "funcionario__email")
    readonly_fields = ("codigo", "numero", "verificada_por", "verificada_en")


@admin.register(Aviso)
class AvisoAdmin(admin.ModelAdmin):
    list_display = ("destinatario", "tipo", "mensaje", "creado", "leido")
    list_filter = ("tipo", "leido")


@admin.register(CompromisoTrimestral)
class CompromisoAdmin(admin.ModelAdmin):
    list_display = ("funcionario", "periodo", "confirmado_en")
    list_filter = ("periodo",)


@admin.register(ParametroSistema)
class ParametroAdmin(admin.ModelAdmin):
    list_display = ("clave", "valor", "descripcion")
