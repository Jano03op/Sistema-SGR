"""Presentación del tablero del Coordinador (T1, S1/S4/S5).

Pruebas de la página pública del inicio del Coordinador: una sola franja de
indicadores, filtros con recarga automática, metodología en un modal nativo,
semáforo oficial 0–120 % y estado vacío de la cobertura comunitaria. El
Administrador conserva su panel tal como estaba (doble encabezado incluido).
"""
from django.test import override_settings
from django.urls import reverse

from actividades.tests.base import BaseActividades, crear_asignacion
from organizacion.models import CategoriaOrganizacion, OrganizacionComunitaria


def inicio(usuario, client, parametros=None):
    client.force_login(usuario)
    return client.get(reverse('cuentas:inicio'), parametros or {})


@override_settings(PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])
class PresentacionCoordinadorTests(BaseActividades):
    """Reglas de presentación propias del inicio del Coordinador (T1)."""

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.categoria = CategoriaOrganizacion.objects.create(nombre='Junta de vecinos')
        cls.organizacion = OrganizacionComunitaria.objects.create(
            nombre='Junta de Vecinos Demo', delegacion=cls.delegacion, categoria=cls.categoria)

    def inicio(self, usuario=None, parametros=None):
        return inicio(usuario or self.coordinador, self.client, parametros)

    def preparar_cumplimiento(self):
        """50 % del resultado personal: 1 aprobada sobre una meta de 2."""
        crear_asignacion(self.funcionario, self.item, objetivo=2)
        actividad = self.crear_actividad()
        self.crear_evidencia(actividad).aprobar(self.delegado)
        actividad.revisar_puntaje(
            self.delegado, revision=actividad.revision_puntaje,
            tipo='ejecucion', beneficiario='otro', puntuar=True)

    def test_una_sola_franja_de_indicadores_sin_duplicados(self):
        self.preparar_cumplimiento()
        r = self.inicio()
        # La franja compacta de 5 indicadores reemplaza a las dos filas legadas.
        self.assertContains(r, 'Resultado global</dt><dd>')
        self.assertContains(r, 'Delegaciones / Funcionarios</dt><dd>')
        self.assertContains(r, 'Actividades registradas</dt><dd>')
        self.assertContains(r, 'Evidencias pendientes</dt><dd>')
        self.assertContains(r, 'Organizaciones vinculadas</dt><dd>')
        # La tabla inferior duplicada y las tarjetas legadas ya no existen.
        self.assertNotContains(r, 'Resultado por delegación')
        self.assertNotContains(r, 'Funcionarios atrasados')
        self.assertNotContains(r, 'Funcionarios sin meta')

    def test_boton_secundario_ver_delegaciones(self):
        self.preparar_cumplimiento()
        r = self.inicio()
        self.assertContains(r, 'Ver delegaciones →')
        self.assertNotContains(r, '>Ver detalle<')

    def test_filtros_autoenviados_sin_aplicar_ni_restablecer(self):
        self.preparar_cumplimiento()
        r = self.inicio()
        self.assertContains(r, 'data-dos-auto')
        self.assertNotContains(r, '>Aplicar</button>')
        self.assertNotContains(r, 'Restablecer')
        # Sin filtros activos no hay «Limpiar»; con un filtro sí, y en línea.
        self.assertNotContains(r, '>Limpiar</a>')
        filtrado = self.inicio(parametros={'delegacion': self.otra_delegacion.pk})
        self.assertContains(filtrado, '>Limpiar</a>')

    def test_metodologia_unica_en_un_modal_nativo(self):
        self.preparar_cumplimiento()
        r = self.inicio()
        self.assertContains(r, '? Metodología')
        self.assertContains(r, 'data-dialogo="dos-metodologia"')
        self.assertContains(r, '<dialog id="dos-metodologia"')
        # Los 3 enlaces repetitivos «Ver datos como tabla» desaparecen para el
        # Coordinador; el Administrador conserva su panel con las tablas.
        self.assertNotContains(r, 'Ver datos como tabla')
        self.assertContains(self.inicio(self.administrador), 'Ver datos como tabla')

    def test_la_cobertura_sin_organizaciones_vinculadas_muestra_estado_vacio(self):
        self.preparar_cumplimiento()
        r = self.inicio()
        self.assertContains(r, 'Sin organizaciones vinculadas en el período', count=1)
        self.assertNotContains(r, 'class="dos-org-fila"')
        self.assertContains(self.inicio(self.administrador), 'class="dos-org-fila"')
        # Nunca una píldora celeste con ancho para un cero real.
        self.assertNotContains(r, 'dos-pila-vinculo')
        self.crear_actividad(organizacion=self.organizacion)
        con_vinculo = self.inicio()
        self.assertContains(con_vinculo, 'dos-pila-vinculo')
        self.assertContains(con_vinculo, '1 con vínculo')


@override_settings(PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])
class SemaforoOficialTests(BaseActividades):
    """Semáforo oficial 0–120 % en «Cumplimiento por delegación» (T1, S1)."""

    def preparar(self, cantidad, objetivo):
        crear_asignacion(self.funcionario, self.item, objetivo=objetivo)
        for _ in range(cantidad):
            actividad = self.crear_actividad()
            self.crear_evidencia(actividad).aprobar(self.delegado)
            actividad.revisar_puntaje(
                self.delegado, revision=actividad.revision_puntaje,
                tipo='ejecucion', beneficiario='otro', puntuar=True)
        return inicio(self.coordinador, self.client)

    def test_amarillo_a_medio_camino(self):
        r = self.preparar(1, objetivo=2)  # 50 %: ámbar.
        self.assertContains(r, 'dos-seg-warn')
        self.assertContains(r, '--dos-w: 50%')
        self.assertNotContains(r, 'dos-actual')

    def test_esmeralda_al_completar_y_badge_del_excedente(self):
        # 150 % se recorta al tope individual 120 %: esmeralda al 100 % + badge.
        r = self.preparar(3, objetivo=2)
        self.assertContains(r, 'dos-seg-ok')
        self.assertContains(r, '--dos-w: 100%')
        self.assertContains(r, '+20% extra')

    def test_rojo_sin_avance_y_sin_azul_de_panel(self):
        crear_asignacion(self.funcionario, self.item, objetivo=2)  # 0 % sin registros.
        r = inicio(self.coordinador, self.client)
        # La delegación B no tiene personal: su promedio vacío es 0 %, rojo.
        self.assertContains(r, 'dos-seg-bad')
        self.assertNotContains(r, 'dos-actual')
