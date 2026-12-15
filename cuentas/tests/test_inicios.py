"""Inicios de Coordinador, Delegado y Funcionario con cifras reales."""
from django.test import override_settings
from django.urls import reverse

from actividades.tests.base import BaseActividades, crear_asignacion
from indicadores.models import MetaItem
from organizacion.tests.test_navegacion import EnlacesNavbar


@override_settings(PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])
class InicioConDatosTests(BaseActividades):
    def setUp(self):
        MetaItem.objects.create(item=self.item, periodo=self.periodo, objetivo=4, peso=100)
        crear_asignacion(self.funcionario, self.item, objetivo=4)

    def inicio(self, usuario):
        self.client.force_login(usuario)
        return self.client.get(reverse('cuentas:inicio'), follow=True)

    def test_ningun_inicio_muestra_guiones(self):
        for usuario in (self.funcionario, self.delegado, self.coordinador):
            with self.subTest(rol=usuario.rol):
                self.assertNotContains(self.inicio(usuario), '<div class="n">—</div>')

    def test_todos_comparten_el_mismo_cumplimiento(self):
        evidencia = self.crear_evidencia()
        evidencia.aprobar(self.delegado)
        actividad = evidencia.actividad
        actividad.revisar_puntaje(self.delegado, revision=actividad.revision_puntaje,
                                  tipo='ejecucion', beneficiario='otro', puntuar=True)  # 1 de 4 = 25 %
        for usuario in (self.funcionario, self.delegado, self.coordinador):
            with self.subTest(rol=usuario.rol):
                respuesta = self.inicio(usuario)
                if usuario.rol == 'Delegado':
                    # El inicio compacto muestra el avance del equipo como
                    # medidor lineal, con la misma cifra canónica.
                    self.assertContains(respuesta, '<b>25%</b>')
                    self.assertEqual(
                        respuesta.context['inicio_operativo']['equipo']['total'], 25)
                elif usuario.rol == 'Coordinador':
                    self.assertContains(respuesta, '<dt>Resultado global</dt><dd>25 %</dd>', html=True)
                else:
                    self.assertContains(respuesta,
                                        '<span class="inicio-f-progreso-valor">25%</span>',
                                        html=True)

    def test_pendientes_y_rechazadas(self):
        self.crear_evidencia()
        self.crear_evidencia().rechazar(self.delegado, 'Foto borrosa')
        r = self.inicio(self.funcionario)
        self.assertContains(r, '<span class="inicio-f-accion-cantidad">1</span>',
                            count=2, html=True)
        self.assertContains(r, 'Por validar')
        self.assertContains(r, 'Evidencias a corregir')
        # El delegado ya no tiene la fila de KPIs: la cifra vive en la
        # pestaña «Por verificar» de la bandeja compacta.
        self.assertContains(self.inicio(self.delegado),
                            '<span class="mod-contador">1</span>', html=True)

    def test_inicio_enlaza_funcionarios_y_lista_delegaciones_e_items(self):
        inicio = self.inicio(self.delegado)
        destino = reverse('cuentas:funcionarios_list')
        self.assertIn((destino, 'Funcionarios'), EnlacesNavbar(inicio.content.decode()).enlaces)
        self.assertContains(self.client.get(destino), self.funcionario.get_full_name())
        self.assertContains(self.inicio(self.coordinador), self.delegacion.nombre)
        inicio_funcionario = self.inicio(self.funcionario)
        self.assertContains(inicio_funcionario, 'Ver mi progreso completo →')
        self.assertEqual(inicio_funcionario.context['filas'][0].item.nombre,
                         self.item.nombre)

    def test_sin_periodo_abierto_no_falla(self):
        self.periodo.abierto = False
        self.periodo.save()
        for usuario in (self.funcionario, self.delegado, self.coordinador):
            with self.subTest(rol=usuario.rol):
                r = self.inicio(usuario)
                self.assertEqual(r.status_code, 200)
                self.assertContains(r, 'No hay un período abierto.')
