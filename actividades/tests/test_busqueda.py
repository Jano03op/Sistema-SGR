"""HU-10: buscar una actividad por su código, solo dentro del alcance del usuario."""

from django.urls import reverse

from .test_vistas import BaseVistas, url

NO_ENCONTRADA = "No se encontró ninguna actividad"


class BuscarPorCodigo(BaseVistas):
    def buscar(self, codigo):
        return self.client.get(url("buscar_codigo"), {"codigo": codigo})

    def test_el_funcionario_encuentra_su_actividad(self):
        actividad = self.crear_actividad(descripcion="Visita propia de prueba")
        self.entrar(self.funcionario)
        respuesta = self.buscar(actividad.codigo)
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, actividad.codigo)
        self.assertContains(respuesta, "Visita propia de prueba")

    def test_ignora_mayusculas_y_espacios(self):
        actividad = self.crear_actividad(descripcion="Visita propia de prueba")
        self.entrar(self.funcionario)
        respuesta = self.buscar(f"  {actividad.codigo.lower()}  ")
        self.assertContains(respuesta, "Visita propia de prueba")

    def test_el_delegado_encuentra_actividades_de_su_delegacion(self):
        actividad = self.crear_actividad(descripcion="Visita de la delegacion A")
        self.entrar(self.delegado)
        respuesta = self.buscar(actividad.codigo)
        self.assertContains(respuesta, "Visita de la delegacion A")

    def test_el_funcionario_no_encuentra_la_de_un_companero(self):
        actividad = self.crear_actividad(
            funcionario=self.companero, descripcion="Reservada del companero")
        self.entrar(self.funcionario)
        respuesta = self.buscar(actividad.codigo)
        self.assertEqual(respuesta.status_code, 200)
        self.assertNotContains(respuesta, "Reservada del companero")
        self.assertContains(respuesta, NO_ENCONTRADA)

    def test_el_delegado_de_otra_delegacion_no_la_encuentra(self):
        actividad = self.crear_actividad(descripcion="Reservada de la delegacion A")
        self.entrar(self.delegado_ajeno)
        respuesta = self.buscar(actividad.codigo)
        self.assertNotContains(respuesta, "Reservada de la delegacion A")
        self.assertContains(respuesta, NO_ENCONTRADA)

    def test_un_codigo_inexistente_responde_igual_que_uno_ajeno(self):
        self.entrar(self.funcionario)
        respuesta = self.buscar("ACT-2026-999999")
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, NO_ENCONTRADA)

    def test_sin_codigo_solo_muestra_el_formulario(self):
        self.entrar(self.funcionario)
        respuesta = self.client.get(url("buscar_codigo"))
        self.assertEqual(respuesta.status_code, 200)
        self.assertNotContains(respuesta, NO_ENCONTRADA)

    def test_el_resultado_enlaza_a_la_foto_y_el_delegado_tambien_a_revisar(self):
        evidencia = self.crear_evidencia()
        codigo = evidencia.actividad.codigo
        self.entrar(self.funcionario)
        self.assertContains(
            self.buscar(codigo), url("archivo_evidencia", evidencia.pk))
        self.entrar(self.delegado)
        respuesta = self.buscar(codigo)
        self.assertContains(respuesta, url("archivo_evidencia", evidencia.pk))
        self.assertContains(respuesta, url("validar", evidencia.pk))

    def test_anonimo_es_enviado_al_acceso(self):
        respuesta = self.client.get(url("buscar_codigo"))
        self.assertEqual(respuesta.status_code, 302)
        self.assertIn(reverse("cuentas:login"), respuesta["Location"])

    def test_coordinador_y_administrador_reciben_403(self):
        for usuario in (self.coordinador, self.administrador):
            self.entrar(usuario)
            with self.subTest(rol=usuario.rol):
                self.assertEqual(
                    self.client.get(url("buscar_codigo")).status_code, 403)
