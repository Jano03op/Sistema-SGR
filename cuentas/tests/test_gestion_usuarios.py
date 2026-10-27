"""Gestión de usuarios y delegaciones por Coordinador y Delegado (el CRUD del Administrador no cambia)."""
from django.core.exceptions import PermissionDenied
from django.test import override_settings
from django.urls import reverse

from actividades.tests.base import BaseActividades, crear_usuario
from organizacion.models import Delegacion
from ..gestion import crear_usuario_a_cargo, eliminar_usuario_a_cargo
from ..models import Usuario
from ..validadores import Rol

CLAVE_NUEVA = "Faro!Bruma-73_Cauce"


@override_settings(PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"])
class GestionBase(BaseActividades):
    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.companero = crear_usuario("companero@example.com", Rol.FUNCIONARIO, cls.delegacion, cls.cargo)
        cls.funcionario_b = crear_usuario("funcionario.b@example.com", Rol.FUNCIONARIO, cls.otra_delegacion, cls.cargo)
        cls.otro_coordinador = crear_usuario("coordinador.2@example.com", Rol.COORDINADOR)

    def entrar(self, usuario):
        self.client.force_login(usuario)

    def url(self, nombre, *args):
        return reverse(f"cuentas:{nombre}", args=args)

    def datos_nuevo(self, **cambios):
        datos = dict(email="nuevo@example.com", first_name="Nora", last_name="Díaz", rol=Rol.FUNCIONARIO,
                     delegacion=self.delegacion.pk, cargo=self.cargo.pk, is_active="on",
                     contrasena1=CLAVE_NUEVA, contrasena2=CLAVE_NUEVA)
        datos.update(cambios)
        return datos

    def datos_de(self, usuario, **cambios):
        datos = dict(email=usuario.email, first_name=usuario.first_name, last_name=usuario.last_name, rol=usuario.rol,
                     delegacion=usuario.delegacion_id or "", cargo=usuario.cargo_id or "",
                     is_active="on" if usuario.is_active else "", contrasena1="", contrasena2="")
        datos.update(cambios)
        return datos


class AccesoALaGestionTests(GestionBase):
    def test_solo_coordinador_y_delegado_entran_y_el_administrador_conserva_su_crud(self):
        rutas = [self.url("gestion_usuarios_list"), self.url("gestion_usuario_crear"),
                 self.url("gestion_usuario_editar", self.funcionario.pk)]
        for usuario, esperado in ((self.coordinador, 200), (self.delegado, 200), (self.funcionario, 403),
                                  (self.administrador, 403)):
            self.entrar(usuario)
            for ruta in rutas:
                with self.subTest(rol=usuario.rol, ruta=ruta):
                    self.assertEqual(self.client.get(ruta).status_code, esperado)
        self.client.logout()
        self.assertEqual(self.client.get(rutas[0]).status_code, 302)
        self.entrar(self.administrador)
        self.assertEqual(self.client.get(reverse("cuentas:usuarios_list")).status_code, 200)

    def test_coordinador_y_delegado_siguen_sin_acceso_al_crud_del_administrador(self):
        for usuario in (self.coordinador, self.delegado):
            self.entrar(usuario)
            for nombre in ("usuarios_list", "usuario_crear"):
                self.assertEqual(self.client.get(reverse(f"cuentas:{nombre}")).status_code, 403)

    def test_un_delegado_inactivo_no_gestiona(self):
        self.entrar(self.delegado)
        Usuario.objects.filter(pk=self.delegado.pk).update(is_active=False)
        self.assertEqual(self.client.get(self.url("gestion_usuarios_list")).status_code, 302)


class GestionDelCoordinadorTests(GestionBase):
    def setUp(self):
        self.entrar(self.coordinador)

    def test_la_lista_incluye_todo_menos_administradores(self):
        r = self.client.get(self.url("gestion_usuarios_list"))
        for usuario in (self.funcionario, self.funcionario_b, self.delegado, self.otro_coordinador):
            self.assertContains(r, usuario.email)
        self.assertNotContains(r, self.administrador.email)

    def test_crea_coordinador_delegado_y_funcionario(self):
        for i, (rol, delegacion, cargo) in enumerate(((Rol.COORDINADOR, "", ""), (Rol.DELEGADO, self.delegacion.pk, ""),
                                                      (Rol.FUNCIONARIO, self.delegacion.pk, self.cargo.pk))):
            with self.subTest(rol=rol):
                r = self.client.post(self.url("gestion_usuario_crear"), self.datos_nuevo(
                    email=f"nuevo{i}@example.com", rol=rol, delegacion=delegacion, cargo=cargo))
                self.assertRedirects(r, self.url("gestion_usuarios_list"), fetch_redirect_response=False)
                self.assertEqual(Usuario.objects.get(email=f"nuevo{i}@example.com").rol, rol)

    def test_no_puede_crear_ni_ascender_a_administrador(self):
        r = self.client.post(self.url("gestion_usuario_crear"), self.datos_nuevo(rol=Rol.ADMINISTRADOR, delegacion="", cargo=""))
        self.assertEqual(r.status_code, 200)
        self.assertFalse(Usuario.objects.filter(email="nuevo@example.com").exists())
        r = self.client.post(self.url("gestion_usuario_editar", self.funcionario.pk),
                             self.datos_de(self.funcionario, rol=Rol.ADMINISTRADOR, delegacion="", cargo=""))
        self.assertEqual(r.status_code, 200)
        self.assertEqual(Usuario.objects.get(pk=self.funcionario.pk).rol, Rol.FUNCIONARIO)

    def test_las_cuentas_de_administrador_no_existen_para_el_coordinador(self):
        for nombre in ("gestion_usuario_editar", "gestion_usuario_desactivar", "gestion_usuario_activar", "gestion_usuario_eliminar"):
            with self.subTest(ruta=nombre):
                ruta = self.url(nombre, self.administrador.pk)
                self.assertEqual(self.client.post(ruta, self.datos_de(self.administrador)).status_code, 404)
        self.assertTrue(Usuario.objects.get(pk=self.administrador.pk).is_active)

    def test_edita_cuentas_de_cualquier_delegacion(self):
        r = self.client.post(self.url("gestion_usuario_editar", self.funcionario_b.pk),
                             self.datos_de(self.funcionario_b, first_name="Renombrada"))
        self.assertRedirects(r, self.url("gestion_usuarios_list"), fetch_redirect_response=False)
        self.assertEqual(Usuario.objects.get(pk=self.funcionario_b.pk).first_name, "Renombrada")

    def test_desactiva_y_reactiva(self):
        self.client.post(self.url("gestion_usuario_desactivar", self.companero.pk))
        self.assertFalse(Usuario.objects.get(pk=self.companero.pk).is_active)
        self.client.post(self.url("gestion_usuario_activar", self.companero.pk))
        self.assertTrue(Usuario.objects.get(pk=self.companero.pk).is_active)

    def test_no_se_desactiva_ni_se_elimina_a_si_mismo(self):
        self.client.post(self.url("gestion_usuario_desactivar", self.coordinador.pk))
        self.assertTrue(Usuario.objects.get(pk=self.coordinador.pk).is_active)
        self.client.post(self.url("gestion_usuario_eliminar", self.coordinador.pk))
        self.assertTrue(Usuario.objects.filter(pk=self.coordinador.pk).exists())

    def test_elimina_una_cuenta_sin_historia(self):
        r = self.client.post(self.url("gestion_usuario_eliminar", self.otro_coordinador.pk))
        self.assertRedirects(r, self.url("gestion_usuarios_list"), fetch_redirect_response=False)
        self.assertFalse(Usuario.objects.filter(pk=self.otro_coordinador.pk).exists())
        self.assertContains(self.client.get(self.url("gestion_usuario_eliminar", self.funcionario.pk)), "Confirmar eliminación")

    def test_la_lista_ofrece_eliminar(self):
        self.assertContains(self.client.get(self.url("gestion_usuarios_list")), self.url("gestion_usuario_eliminar", self.funcionario.pk))


class GestionDelDelegadoTests(GestionBase):
    def setUp(self):
        self.entrar(self.delegado)

    def test_la_lista_trae_solo_funcionarios_de_su_delegacion(self):
        r = self.client.get(self.url("gestion_usuarios_list"))
        for usuario in (self.funcionario, self.companero):
            self.assertContains(r, usuario.email)
        for ajeno in (self.funcionario_b, self.delegado, self.delegado_ajeno, self.coordinador, self.administrador):
            self.assertNotContains(r, ajeno.email)

    def test_crea_funcionarios_con_rol_y_delegacion_fijos_aunque_se_manipule_el_envio(self):
        r = self.client.post(self.url("gestion_usuario_crear"), self.datos_nuevo(
            rol=Rol.COORDINADOR, delegacion=self.otra_delegacion.pk, cargo=self.cargo.pk))
        self.assertRedirects(r, self.url("gestion_usuarios_list"), fetch_redirect_response=False)
        nuevo = Usuario.objects.get(email="nuevo@example.com")
        self.assertEqual((nuevo.rol, nuevo.delegacion_id), (Rol.FUNCIONARIO, self.delegacion.pk))

    def test_el_servicio_rechaza_roles_o_delegaciones_ajenas_aunque_omita_el_formulario(self):
        for cambios in ({"rol": Rol.COORDINADOR, "delegacion": None, "cargo": None},
                        {"delegacion": self.otra_delegacion}):
            datos = dict(self.datos_nuevo(rol=Rol.FUNCIONARIO), delegacion=self.delegacion, cargo=self.cargo,
                         is_active=True)
            datos.update(cambios)
            with self.subTest(cambios=list(cambios)):
                with self.assertRaises(PermissionDenied):
                    crear_usuario_a_cargo(self.delegado, datos)
        self.assertFalse(Usuario.objects.filter(email="nuevo@example.com").exists())

    def test_edita_su_equipo_y_no_cambia_el_rol_aunque_se_envie(self):
        r = self.client.post(self.url("gestion_usuario_editar", self.funcionario.pk),
                             self.datos_de(self.funcionario, first_name="Renombrado", rol=Rol.COORDINADOR))
        self.assertRedirects(r, self.url("gestion_usuarios_list"), fetch_redirect_response=False)
        editado = Usuario.objects.get(pk=self.funcionario.pk)
        self.assertEqual((editado.first_name, editado.rol), ("Renombrado", Rol.FUNCIONARIO))

    def test_cuentas_de_otra_delegacion_u_otro_rol_no_existen_para_el_delegado(self):
        for ajeno in (self.funcionario_b, self.delegado_ajeno, self.coordinador, self.administrador):
            for nombre in ("gestion_usuario_editar", "gestion_usuario_desactivar", "gestion_usuario_activar"):
                with self.subTest(ajeno=ajeno.email, ruta=nombre):
                    self.assertEqual(self.client.post(self.url(nombre, ajeno.pk), self.datos_de(ajeno)).status_code, 404)
        self.assertTrue(Usuario.objects.get(pk=self.funcionario_b.pk).is_active)

    def test_desactiva_y_reactiva_a_su_equipo(self):
        r = self.client.post(self.url("gestion_usuario_desactivar", self.companero.pk))
        self.assertRedirects(r, self.url("gestion_usuarios_list"), fetch_redirect_response=False)
        self.assertFalse(Usuario.objects.get(pk=self.companero.pk).is_active)
        lista = self.client.get(self.url("gestion_usuarios_list"))
        self.assertContains(lista, "Reactivar")
        self.client.post(self.url("gestion_usuario_activar", self.companero.pk))
        self.assertTrue(Usuario.objects.get(pk=self.companero.pk).is_active)

    def test_no_puede_eliminar_ni_siquiera_con_la_ruta_directa(self):
        ruta = self.url("gestion_usuario_eliminar", self.companero.pk)
        self.assertEqual(self.client.get(ruta).status_code, 403)
        self.assertEqual(self.client.post(ruta).status_code, 403)
        self.assertTrue(Usuario.objects.filter(pk=self.companero.pk).exists())
        self.assertNotContains(self.client.get(self.url("gestion_usuarios_list")), ruta)  # ni siquiera se ofrece
        with self.assertRaises(PermissionDenied):
            eliminar_usuario_a_cargo(self.delegado, self.companero.pk)

    def test_una_cuenta_desactivada_deja_de_entrar(self):
        self.entrar(self.companero)
        self.assertEqual(self.client.get(reverse("cuentas:inicio")).status_code, 200)  # activo: entra
        self.entrar(self.delegado)
        self.client.post(self.url("gestion_usuario_desactivar", self.companero.pk))
        self.entrar(self.companero)
        self.assertEqual(self.client.get(reverse("cuentas:inicio")).status_code, 302)  # desactivado: ya no entra


class DelegacionesDelCoordinadorTests(GestionBase):
    def setUp(self):
        self.entrar(self.coordinador)

    def test_el_coordinador_administra_delegaciones(self):
        self.assertEqual(self.client.get(reverse("organizacion:delegacion_list")).status_code, 200)
        self.assertEqual(self.client.get(reverse("organizacion:delegacion_create")).status_code, 200)
        r = self.client.post(reverse("organizacion:delegacion_create"), {"nombre": "Delegación nueva", "activa": "on"})
        self.assertRedirects(r, reverse("organizacion:delegacion_list"), fetch_redirect_response=False)
        nueva = Delegacion.objects.get(nombre="Delegación nueva")
        self.client.post(reverse("organizacion:delegacion_update", kwargs={"pk": nueva.pk}), {"nombre": "Delegación renombrada"})
        nueva.refresh_from_db()
        self.assertEqual(nueva.nombre, "Delegación renombrada")
        self.client.post(reverse("organizacion:delegacion_delete", kwargs={"pk": nueva.pk}))
        nueva.refresh_from_db()
        self.assertFalse(nueva.activa)
        self.client.post(reverse("organizacion:delegacion_activar", kwargs={"pk": nueva.pk}))
        nueva.refresh_from_db()
        self.assertTrue(nueva.activa)

    def test_los_cargos_siguen_siendo_solo_del_administrador(self):
        for nombre in ("cargo_list", "cargo_create"):
            self.assertEqual(self.client.get(reverse(f"organizacion:{nombre}")).status_code, 403)

    def test_delegado_y_funcionario_no_administran_delegaciones(self):
        for usuario in (self.delegado, self.funcionario):
            self.entrar(usuario)
            self.assertEqual(self.client.get(reverse("organizacion:delegacion_list")).status_code, 403)

    def test_la_lista_ofrece_desactivar_con_confirmacion(self):
        r = self.client.get(reverse("organizacion:delegacion_list"))
        self.assertContains(r, 'popovertarget="conf-')
        self.assertContains(r, "¿Estás seguro?")


class MenusDeGestionTests(GestionBase):
    def test_el_coordinador_ve_usuarios_y_delegaciones_y_el_delegado_sus_funcionarios(self):
        self.entrar(self.coordinador)
        r = self.client.get(reverse("cuentas:inicio"), follow=True)
        self.assertContains(r, reverse("cuentas:gestion_usuarios_list"))
        self.assertContains(r, reverse("organizacion:delegacion_list"))
        self.entrar(self.delegado)
        r = self.client.get(reverse("cuentas:inicio"), follow=True)
        self.assertContains(r, reverse("cuentas:gestion_usuarios_list"))
        self.assertNotContains(r, reverse("organizacion:delegacion_list"))
