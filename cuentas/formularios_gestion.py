"""Formularios de gestión de usuarios para Coordinador y Delegado (el Administrador usa los de `formularios.py`)."""
from .formularios import FormularioUsuario
from .permisos import roles_asignables
from .validadores import Rol


class FormularioGestionUsuario(FormularioUsuario):
    """Acota el rol y la delegación según quién gestiona.

    Coordinador: puede asignar Coordinador, Delegado o Funcionario (no Administrador).
    Delegado:    rol Funcionario y su propia delegación fijos (campos de solo lectura; el servicio vuelve a comprobarlo).
    """

    def __init__(self, *args, actor, **kwargs):
        super().__init__(*args, **kwargs)
        self.actor = actor
        permitidos = roles_asignables(actor)
        self.fields["rol"].choices = [(valor, nombre) for valor, nombre in self.fields["rol"].choices
                                      if not valor or valor in permitidos]
        if actor.rol == Rol.DELEGADO:
            for nombre in ("rol", "delegacion"):
                self.fields[nombre].disabled = True
            self.initial["rol"] = Rol.FUNCIONARIO
            self.initial["delegacion"] = actor.delegacion_id


class FormularioGestionCrear(FormularioGestionUsuario):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["contrasena1"].required = True
        self.fields["contrasena2"].required = True


class FormularioGestionEditar(FormularioGestionUsuario):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["contrasena1"].help_text += " Deje ambos campos vacíos para conservar la contraseña."
