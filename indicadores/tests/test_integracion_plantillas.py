"""Plantillas y asignaciones se alcanzan entre sí desde la interfaz real (S3).

``BaseAsignaciones`` aporta delegación, cargo, dos funcionarios compatibles, uno de otro
cargo, uno de otra delegación y la plantilla del período abierto. Las pruebas usan el
cliente HTTP autenticado del Delegado y leen lo que la página realmente ofrece.
"""
import re
from html.parser import HTMLParser

from django.test import override_settings
from django.urls import reverse

from indicadores.models import AsignacionMetaFuncionario, MetaItem
from indicadores.tests.asignaciones_fixtures import BaseAsignaciones

ASIGNACIONES = 'indicadores:asignaciones'
PLANTILLAS = 'indicadores:metas'
ETIQUETA_ASIGNACIONES = 'Ver asignaciones de este cargo'
ETIQUETA_PLANTILLA = 'Ver plantilla del cargo'
ETIQUETA_COPIA = 'Completar asignaciones faltantes de esta delegación'


class Enlaces(HTMLParser):
    """Todos los ``a`` de la página, con su texto normalizado."""

    def __init__(self, html):
        super().__init__()
        self.enlace = None
        self.enlaces = []
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        if tag == 'a':
            self.enlace = [dict(attrs).get('href') or '', '']

    def handle_data(self, data):
        if self.enlace is not None:
            self.enlace[1] += data

    def handle_endtag(self, tag):
        if tag == 'a' and self.enlace is not None:
            self.enlaces.append((self.enlace[0], ' '.join(self.enlace[1].split())))
            self.enlace = None


def enlaces(html):
    return Enlaces(html).enlaces


def href_de(html, etiqueta):
    for href, texto in enlaces(html):
        if texto == etiqueta:
            return href
    return None


def parametros(href):
    return dict(re.findall(r'([^?&=]+)=([^&]*)', href or ''))


def absoluto(base, href):
    """Resuelve como el navegador un enlace relativo devuelto por la propia página."""
    if not href:
        return None
    return href if href.startswith('/') else base + href


@override_settings(PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])
class IntegracionPlantillasTests(BaseAsignaciones):
    def abrir(self, nombre, datos=None, usuario=None):
        self.client.force_login(usuario or self.delegado)
        respuesta = self.client.get(reverse(nombre), datos or {})
        self.assertEqual(respuesta.status_code, 200)
        return respuesta.content.decode()

    def filas(self, funcionario):
        return {a.item_id: (a.peso, a.objetivo) for a in AsignacionMetaFuncionario.objects.filter(
            funcionario=funcionario, periodo=self.periodo)}

    def test_la_plantilla_ofrece_las_asignaciones_de_su_cargo(self):
        html = self.abrir(PLANTILLAS, {'cargo': self.cargo.pk, 'periodo': self.periodo.pk})
        href = href_de(html, ETIQUETA_ASIGNACIONES)
        self.assertIsNotNone(href, 'la página de plantillas no ofrece las asignaciones')
        self.assertEqual(parametros(href).get('cargo'), str(self.cargo.pk))
        self.assertEqual(parametros(href).get('periodo'), str(self.periodo.pk))

    def test_la_asignacion_vuelve_a_la_plantilla_de_su_cargo(self):
        html = self.abrir(ASIGNACIONES, {'funcionario': self.funcionario.pk,
                                        'periodo': self.periodo.pk})
        href = href_de(html, ETIQUETA_PLANTILLA)
        self.assertIsNotNone(href, 'la asignación no ofrece volver a su plantilla')
        self.assertTrue(href.startswith(reverse(PLANTILLAS)))
        # El cargo se deriva del funcionario, no de un parámetro suelto.
        self.assertEqual(parametros(href).get('cargo'), str(self.funcionario.cargo_id))
        self.assertEqual(parametros(href).get('periodo'), str(self.periodo.pk))

    def test_el_filtro_de_cargo_limita_las_personas_sin_ampliar_el_alcance(self):
        html = self.abrir(ASIGNACIONES, {'cargo': self.otro_cargo.pk,
                                        'periodo': self.periodo.pk})
        personas = [p for href, _ in enlaces(html) for p in [parametros(href).get('funcionario')]
                    if p]
        self.assertIn(str(self.funcionario_otro_cargo.pk), personas)
        self.assertNotIn(str(self.funcionario.pk), personas)
        # Nunca aparece alguien de otra delegación, ni siquiera con un cargo válido.
        # Los funcionarios de la base comparten nombre: se compara el correo de la ficha.
        self.assertNotIn(self.funcionario_ajeno.email, html)

    def test_la_copia_delegacion_completa_se_ofrece_fuera_de_la_ficha_personal(self):
        # Sin funcionario elegido no hay ficha personal, y la copia masiva debe seguir ahí.
        html = self.abrir(ASIGNACIONES, {'periodo': self.periodo.pk})
        self.assertIn(ETIQUETA_COPIA, html)

    def test_copiar_cuenta_funcionarios_y_no_filas_de_metas(self):
        self.client.force_login(self.delegado)
        respuesta = self.client.post(reverse(ASIGNACIONES),
                                     {'accion': 'copiar', 'periodo': self.periodo.pk},
                                     follow=True)
        self.assertEqual(respuesta.status_code, 200)
        # 3 ítems × 2 personas = 6 filas, pero son 2 funcionarios.
        self.assertEqual(AsignacionMetaFuncionario.objects.count(), 6)
        self.assertContains(respuesta, 'asignaciones faltantes de 2 funcionario(s)')
        self.assertNotContains(respuesta, 'asignaciones faltantes de 6 funcionario(s)')

    def test_la_nota_de_la_copia_declara_el_alcance_real(self):
        """La nota no puede negar lo que la copia hace: cubre todos los cargos de la delegación."""
        html = self.abrir(ASIGNACIONES, {'periodo': self.periodo.pk})
        self.assertIn(ETIQUETA_COPIA, html)
        self.assertIn('todos los cargos de esta delegación', html)
        self.assertIn('No sobrescribe asignaciones existentes', html)
        self.assertIn('no toca otras delegaciones', html)
        self.assertNotIn('ni toca otros cargos o delegaciones', html)

    def test_la_copia_completa_personas_de_otros_cargos_de_esta_delegacion(self):
        # Segundo cargo de la misma delegación, con plantilla propia en el período abierto.
        MetaItem.objects.create(item=self.segundo_item_otro_cargo, periodo=self.periodo,
                                objetivo=8, peso=100)
        self.guardar(self.funcionario, {self.item.pk: (70, 12), self.segundo_item.pk: (30, 5)})
        self.client.force_login(self.delegado)
        respuesta = self.client.post(reverse(ASIGNACIONES),
                                     {'accion': 'copiar', 'periodo': self.periodo.pk},
                                     follow=True)
        self.assertEqual(respuesta.status_code, 200)
        # El otro cargo de la delegación también recibe sus asignaciones faltantes.
        self.assertEqual(self.filas(self.funcionario_otro_cargo),
                         {self.segundo_item_otro_cargo.pk: (100, 8)})
        self.assertEqual(self.filas(self.funcionario_2),
                         {self.item.pk: (60, 10), self.segundo_item.pk: (30, 5),
                          self.item_inactivo.pk: (10, 3)})
        # Lo ya guardado no se pisa y la otra delegación queda sin filas.
        self.assertEqual(self.filas(self.funcionario),
                         {self.item.pk: (70, 12), self.segundo_item.pk: (30, 5)})
        self.assertFalse(AsignacionMetaFuncionario.objects.filter(
            funcionario=self.funcionario_ajeno).exists())
        # Recibieron 2 personas (la tercera ya tenía filas), no las 4 filas creadas.
        self.assertContains(respuesta, 'asignaciones faltantes de 2 funcionario(s)')
        self.assertNotContains(respuesta, 'asignaciones faltantes de 4 funcionario(s)')

        self.guardar(self.funcionario, {self.item.pk: (70, 12), self.segundo_item.pk: (30, 5)})
        self.client.force_login(self.delegado)
        self.client.post(reverse(ASIGNACIONES),
                         {'accion': 'copiar', 'periodo': self.periodo.pk})
        self.assertEqual(self.filas(self.funcionario),
                         {self.item.pk: (70, 12), self.segundo_item.pk: (30, 5)})
        self.assertEqual(self.filas(self.funcionario_2),
                         {self.item.pk: (60, 10), self.segundo_item.pk: (30, 5),
                          self.item_inactivo.pk: (10, 3)})

    def test_guardar_una_asignacion_no_cambia_la_plantilla_del_cargo(self):
        plantilla = list(MetaItem.objects.filter(periodo=self.periodo)
                         .order_by('item_id').values_list('item_id', 'objetivo', 'peso'))
        self.guardar(self.funcionario, {self.item.pk: (70, 12), self.segundo_item.pk: (30, 5)})
        self.assertEqual(list(MetaItem.objects.filter(periodo=self.periodo)
                              .order_by('item_id').values_list('item_id', 'objetivo', 'peso')),
                         plantilla)

    def instantanea(self):
        """Estado completo de las asignaciones personales, para comparar antes/después."""
        return list(AsignacionMetaFuncionario.objects.order_by('pk').values_list(
            'pk', 'funcionario_id', 'item_id', 'periodo_id', 'peso', 'objetivo'))

    def test_recorrido_plantilla_asignacion_y_regreso(self):
        """Los enlaces reales de ida y vuelta conservan delegación, cargo y período."""
        self.client.force_login(self.delegado)
        plantilla = self.client.get(reverse(PLANTILLAS),
                                   {'cargo': self.cargo.pk, 'periodo': self.periodo.pk})
        self.assertEqual(plantilla.status_code, 200)
        html = plantilla.content.decode()
        ida = absoluto(reverse(PLANTILLAS), href_de(html, ETIQUETA_ASIGNACIONES))
        self.assertIsNotNone(ida, 'la plantilla no ofreció el enlace de ida')

        asignaciones = self.client.get(ida)
        self.assertEqual(asignaciones.status_code, 200)
        html = asignaciones.content.decode()
        # Llegamos al cargo y período del enlace, no a otro alcance.
        self.assertIn(self.delegacion.nombre, html)
        self.assertIn(self.cargo.nombre, html)
        self.assertIn(self.periodo.nombre, html)
        self.assertNotIn(self.funcionario_otro_cargo.email, html)

        # Persona elegida explícitamente desde los enlaces que devolvió la página.
        elegida = next(href for href, _ in enlaces(html)
                       if parametros(href).get('funcionario') == str(self.funcionario_2.pk))
        detalle = self.client.get(absoluto(reverse(ASIGNACIONES), elegida))
        self.assertEqual(detalle.status_code, 200)
        html = detalle.content.decode()
        self.assertIn(f'name="funcionario" value="{self.funcionario_2.pk}"', html)
        self.assertIn(self.delegacion.nombre, html)
        self.assertIn(self.cargo.nombre, html)
        self.assertIn(self.periodo.nombre, html)

        # Vuelta real a la plantilla del cargo con el mismo contexto.
        vuelta = absoluto(reverse(ASIGNACIONES), href_de(html, ETIQUETA_PLANTILLA))
        self.assertIsNotNone(vuelta, 'la asignación no ofreció el regreso a la plantilla')
        regreso = self.client.get(vuelta)
        self.assertEqual(regreso.status_code, 200)
        html = regreso.content.decode()
        self.assertIn(self.delegacion.nombre, html)
        self.assertIn(self.periodo.nombre, html)
        # S4: la vuelta conserva además la persona explícita que se había elegido.
        self.assertEqual(parametros(href_de(html, ETIQUETA_ASIGNACIONES)),
                         {'cargo': str(self.cargo.pk), 'periodo': str(self.periodo.pk),
                          'funcionario': str(self.funcionario_2.pk)})

    def test_editar_plantilla_no_altera_asignaciones(self):
        """Guardar la plantilla del cargo por la UI no toca las asignaciones personales."""
        self.guardar(self.funcionario, {self.item.pk: (70, 12), self.segundo_item.pk: (30, 5)})
        self.guardar(self.funcionario_2, {self.item.pk: (40, 4), self.segundo_item.pk: (60, 6)})
        antes = self.instantanea()
        # Peso de partida: el envío debe cambiarlo, no repetirlo.
        self.assertEqual(MetaItem.objects.get(periodo=self.periodo, item=self.item).peso, 60)
        self.client.force_login(self.delegado)
        respuesta = self.client.post(reverse(PLANTILLAS), {
            'cargo': self.cargo.pk, 'periodo': self.periodo.pk,
            # Los ponderadores incluyen el ítem inactivo (10 %): 65 + 25 + 10 = 100 %.
            f'peso_{self.item.pk}': '65', f'objetivo_{self.item.pk}': '14',
            f'peso_{self.segundo_item.pk}': '25', f'objetivo_{self.segundo_item.pk}': '6',
        })
        self.assertEqual(respuesta.status_code, 302)
        # La plantilla del cargo sí cambió: peso y objetivo.
        self.assertEqual(list(MetaItem.objects.filter(periodo=self.periodo, item=self.item)
                              .values_list('objetivo', 'peso')), [(14, 65)])
        # ...y las asignaciones de los dos compañeros quedaron idénticas.
        self.assertEqual(self.instantanea(), antes)

    def test_admin_copia_solo_delegacion_elegida(self):
        """El Administrador copia en la delegación elegida; la otra queda intacta."""
        # Plantilla y persona elegible en la otra delegación: también sería copiable.
        MetaItem.objects.create(item=self.item_otra_delegacion, periodo=self.periodo,
                                objetivo=5, peso=100)
        self.guardar(self.funcionario, {self.item.pk: (70, 12), self.segundo_item.pk: (30, 5)})
        self.client.force_login(self.administrador)
        respuesta = self.client.post(reverse(ASIGNACIONES), {
            'accion': 'copiar', 'delegacion': self.delegacion.pk,
            'periodo': self.periodo.pk}, follow=True)
        self.assertEqual(respuesta.status_code, 200)
        # 3 filas creadas para 1 persona: el mensaje cuenta personas.
        self.assertContains(respuesta, 'asignaciones faltantes de 1 funcionario(s)')
        self.assertNotContains(respuesta, 'asignaciones faltantes de 3 funcionario(s)')
        self.assertEqual(AsignacionMetaFuncionario.objects.count(), 5)
        self.assertEqual(self.filas(self.funcionario_2),
                         {self.item.pk: (60, 10), self.segundo_item.pk: (30, 5),
                          self.item_inactivo.pk: (10, 3)})
        # Lo ya guardado se conserva y la otra delegación no recibió filas.
        self.assertEqual(self.filas(self.funcionario),
                         {self.item.pk: (70, 12), self.segundo_item.pk: (30, 5)})
        self.assertFalse(AsignacionMetaFuncionario.objects.filter(
            funcionario=self.funcionario_ajeno).exists())
        self.assertEqual(MetaItem.objects.filter(item=self.item_otra_delegacion).count(), 1)
        # Elegir la otra delegación sí crea sus filas: antes no copió por alcance, no por falta de datos.
        respuesta = self.client.post(reverse(ASIGNACIONES), {
            'accion': 'copiar', 'delegacion': self.otra_delegacion.pk,
            'periodo': self.periodo.pk}, follow=True)
        self.assertContains(respuesta, 'asignaciones faltantes de 1 funcionario(s)')
        self.assertEqual(self.filas(self.funcionario_ajeno),
                         {self.item_otra_delegacion.pk: (100, 5)})
        self.assertEqual(AsignacionMetaFuncionario.objects.count(), 6)
        self.assertEqual(self.filas(self.funcionario),
                         {self.item.pk: (70, 12), self.segundo_item.pk: (30, 5)})
