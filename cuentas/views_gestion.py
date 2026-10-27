"""Pantallas de gestión de usuarios para Coordinador y Delegado.

Mismas operaciones que el CRUD del Administrador, acotadas al ámbito de quien gestiona:
  Coordinador: crea, edita, desactiva, reactiva y elimina cuentas que no sean de Administrador.
  Delegado:    crea, edita, desactiva y reactiva Funcionarios de su delegación; no elimina.
"""
from functools import wraps

from django.contrib import messages
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.db.models import ProtectedError, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods

from .formularios_gestion import FormularioGestionCrear, FormularioGestionEditar
from .gestion import (
    cambiar_estado_a_cargo, crear_usuario_a_cargo, editar_usuario_a_cargo, eliminar_usuario_a_cargo,
    usuarios_a_cargo,
)
from .models import Usuario
from .permisos import exigir_gestor_de_usuarios, puede_eliminar_usuarios
from .servicios import ConflictoUsuario
from .validadores import Rol
from .views import ERRORES_ESCRITURA, error_de_escritura, limpiar_sesion_invalida


def gestor_de_usuarios(vista):
    @limpiar_sesion_invalida
    @login_required(login_url="cuentas:login")
    @wraps(vista)
    def autorizada(request, *args, **kwargs):
        exigir_gestor_de_usuarios(request.user)
        return vista(request, *args, **kwargs)
    return autorizada


def _titulos(usuario):
    if usuario.rol == Rol.DELEGADO:
        return "Funcionarios de mi delegación", f"Delegación {usuario.delegacion.nombre}: cree, edite, desactive o reactive a su equipo."
    return "Usuarios", "Cuentas de Coordinadores, Delegados y Funcionarios."


@gestor_de_usuarios
@require_http_methods(["GET"])
def gestion_usuarios_list(request):
    consulta = request.GET.get("q", "").strip()[:100]
    usuarios = usuarios_a_cargo(request.user)
    if consulta:
        usuarios = usuarios.filter(
            Q(email__icontains=consulta) | Q(first_name__icontains=consulta) | Q(last_name__icontains=consulta))
    pagina = Paginator(usuarios, 20).get_page(request.GET.get("page"))
    titulo, subtitulo = _titulos(request.user)
    return render(request, "cuentas/gestion_usuarios_list.html", {
        "page_obj": pagina, "q": consulta, "titulo": titulo, "subtitulo": subtitulo,
        "puede_eliminar": puede_eliminar_usuarios(request.user), "es_delegado": request.user.rol == Rol.DELEGADO,
    })


@gestor_de_usuarios
@require_http_methods(["GET", "POST"])
def gestion_usuario_crear(request):
    formulario = FormularioGestionCrear(data=request.POST if request.method == "POST" else None, actor=request.user)
    estado = 200
    if request.method == "POST" and formulario.is_valid():
        try:
            crear_usuario_a_cargo(request.user, formulario.cleaned_data)
        except ERRORES_ESCRITURA as error:
            _, estado = error_de_escritura(error, formulario)
        else:
            messages.success(request, "La cuenta se creó correctamente.")
            return redirect("cuentas:gestion_usuarios_list")
    return render(request, "cuentas/gestion_usuario_form.html",
                  {"form": formulario, "titulo": "Crear usuario", "es_delegado": request.user.rol == Rol.DELEGADO},
                  status=estado)


@gestor_de_usuarios
@require_http_methods(["GET", "POST"])
def gestion_usuario_editar(request, pk):
    usuario = get_object_or_404(usuarios_a_cargo(request.user), pk=pk)  # fuera del ámbito: no existe
    formulario = FormularioGestionEditar(
        data=request.POST if request.method == "POST" else None, instance=usuario, actor=request.user)
    estado = 200
    if request.method == "POST" and formulario.is_valid():
        try:
            actualizado = editar_usuario_a_cargo(
                request.user, pk, formulario.cleaned_data, formulario.estado_original)
        except Usuario.DoesNotExist:
            _, estado = error_de_escritura(ConflictoUsuario(), formulario)
        except ERRORES_ESCRITURA as error:
            _, estado = error_de_escritura(error, formulario)
        else:
            if actualizado.pk == request.user.pk and formulario.cleaned_data.get("contrasena1"):
                update_session_auth_hash(request, actualizado)
            messages.success(request, "La cuenta se actualizó correctamente.")
            return redirect("cuentas:gestion_usuarios_list")
    return render(request, "cuentas/gestion_usuario_form.html",
                  {"form": formulario, "titulo": "Editar usuario", "objetivo": usuario,
                   "es_delegado": request.user.rol == Rol.DELEGADO}, status=estado)


def _cambiar_estado(request, pk, activo):
    usuario = get_object_or_404(usuarios_a_cargo(request.user), pk=pk)
    try:
        cambiar_estado_a_cargo(request.user, pk, activo)
    except Usuario.DoesNotExist:
        messages.error(request, "La cuenta cambió. Recargue antes de reintentar.")
    except ValidationError as error:
        messages.error(request, " ".join(error.messages))
    except ERRORES_ESCRITURA as error:
        mensaje, _ = error_de_escritura(error)
        messages.error(request, mensaje)
    else:
        messages.success(request, f"La cuenta de {usuario.get_full_name()} se "
                                  f"{'reactivó' if activo else 'desactivó'} correctamente.")
    return redirect("cuentas:gestion_usuarios_list")


@gestor_de_usuarios
@require_http_methods(["POST"])
def gestion_usuario_desactivar(request, pk):
    return _cambiar_estado(request, pk, False)


@gestor_de_usuarios
@require_http_methods(["POST"])
def gestion_usuario_activar(request, pk):
    return _cambiar_estado(request, pk, True)


@gestor_de_usuarios
@require_http_methods(["GET", "POST"])
def gestion_usuario_eliminar(request, pk):
    from django.core.exceptions import PermissionDenied

    if not puede_eliminar_usuarios(request.user):
        raise PermissionDenied("Su rol puede desactivar cuentas, no eliminarlas.")
    usuario = get_object_or_404(usuarios_a_cargo(request.user), pk=pk)
    mensaje, estado = "", 200
    if request.method == "POST":
        try:
            eliminar_usuario_a_cargo(request.user, pk)
        except Usuario.DoesNotExist:
            mensaje, estado = error_de_escritura(ConflictoUsuario())
        except (ProtectedError, *ERRORES_ESCRITURA) as error:
            mensaje, estado = error_de_escritura(error)
        else:
            messages.success(request, "La cuenta se eliminó correctamente.")
            return redirect("cuentas:gestion_usuarios_list")
    return render(request, "cuentas/gestion_usuario_eliminar.html",
                  {"objetivo": usuario, "error": mensaje}, status=estado)
