from django.urls import path

from .vistas import administrador, comun, coordinador, delegado, funcionario

app_name = "agenda"

urlpatterns = [
    path("", comun.inicio, name="inicio"),
    path("avisos/<int:pk>/leer/", comun.aviso_leer, name="aviso_leer"),
    path("evidencias/<int:pk>/", comun.evidencia, name="evidencia"),
    path("tubo/", comun.tubo, name="tubo"),

    # Funcionario (y Delegado en Mis actividades)
    path("perfil/", funcionario.perfil, name="perfil"),
    path("compromiso/", funcionario.compromiso_confirmar, name="compromiso"),
    path("actividades/", funcionario.actividades, name="actividades"),
    path("actividades/nueva/", funcionario.actividad_nueva, name="actividad_nueva"),
    path("actividades/<int:pk>/editar/", funcionario.actividad_editar, name="actividad_editar"),
    path("actividades/<int:pk>/evidencia/", funcionario.actividad_evidencia, name="actividad_evidencia"),
    path("actividades/<int:pk>/tubo/", funcionario.actividad_tubo, name="actividad_tubo"),
    path("actividades/<int:pk>/desactivar/", funcionario.actividad_desactivar, name="actividad_desactivar"),

    # Delegado
    path("delegado/", delegado.dashboard, name="dashboard"),
    path("delegado/ponderaciones/", delegado.ponderaciones, name="ponderaciones"),
    path("delegado/funcionario/<int:pk>/", delegado.funcionario_detalle, name="funcionario_detalle"),
    path("delegado/validacion/", delegado.validacion, name="validacion"),
    path("delegado/validacion/<int:pk>/", delegado.validar, name="validar"),

    # Coordinador y Administrador (consulta)
    path("delegaciones/", coordinador.delegaciones, name="delegaciones"),
    path("delegaciones/<int:pk>/", coordinador.delegacion_detalle, name="delegacion_detalle"),

    # Administrador
    path("administrador/", administrador.panel_admin, name="panel_admin"),
    path("administrador/periodos/", administrador.periodos, name="periodos"),
    path("administrador/parametros/", administrador.parametros, name="parametros"),
]
