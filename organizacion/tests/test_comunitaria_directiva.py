from django.core.exceptions import ValidationError
from django.test import TestCase, override_settings

from cuentas.models import Usuario
from cuentas.validadores import Rol
from organizacion.models import Cargo, CategoriaOrganizacion, Delegacion, OrganizacionComunitaria, PersonaDirectiva


@override_settings(PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])
class DirectivaComunitariaTests(TestCase):
    lista = '/organizacion/comunitarias/'

    def setUp(self):
        self.norte = Delegacion.objects.create(nombre='Norte')
        self.sur = Delegacion.objects.create(nombre='Sur')
        self.cargo_municipal = Cargo.objects.create(nombre='Gestor')
        self.categoria = CategoriaOrganizacion.objects.get_or_create(nombre='Cultural')[0]
        self.admin = Usuario.objects.create_user(
            email='admin@ejemplo.cl', password='Clave!Prueba873',
            first_name='Ana', last_name='Prueba', rol=Rol.ADMINISTRADOR)
        self.funcionario = Usuario.objects.create_user(
            email='func@ejemplo.cl', password='Clave!Prueba873',
            first_name='Rosa', last_name='Prueba', rol=Rol.FUNCIONARIO,
            delegacion=self.norte, cargo=self.cargo_municipal)
        self.propia = OrganizacionComunitaria.objects.create(
            nombre='Propia', delegacion=self.norte, categoria=self.categoria)
        self.ajena = OrganizacionComunitaria.objects.create(
            nombre='Ajena', delegacion=self.sur, categoria=self.categoria)

    def persona(self, organizacion, **extra):
        datos = {'organizacion': organizacion, 'cargo': 'presidente', 'nombre': 'Ana Pérez',
                 'telefono': '+56911111111'}
        datos.update(extra)
        return PersonaDirectiva(**datos)

    def test_cargo_unico_por_organizacion(self):
        self.persona(self.propia).save()
        with self.assertRaises(ValidationError):
            self.persona(self.propia, nombre='Otro Nombre').save()
        self.persona(self.ajena).save()
        self.assertEqual(PersonaDirectiva.objects.count(), 2)

    def test_exige_al_menos_un_contacto(self):
        with self.assertRaises(ValidationError) as error:
            self.persona(self.propia, telefono='', email='').save()
        self.assertIn('telefono', error.exception.message_dict)
        self.persona(self.propia, telefono='', email='ana@ejemplo.cl').save()
        self.assertEqual(PersonaDirectiva.objects.count(), 1)

    def test_ficha_lista_la_directiva(self):
        self.persona(self.propia, cargo='presidente', nombre='Ana Pérez').save()
        self.persona(self.propia, cargo='tesorero', nombre='Luis Soto',
                     telefono='', email='luis@ejemplo.cl').save()
        self.client.force_login(self.admin)
        respuesta = self.client.get(f'{self.lista}{self.propia.pk}/')
        self.assertEqual(respuesta.status_code, 200)
        for texto in ('Presidente', 'Ana Pérez', '+56911111111', 'Tesorero', 'Luis Soto', 'luis@ejemplo.cl'):
            self.assertContains(respuesta, texto)

    def test_administrador_agrega_desde_la_ficha(self):
        self.client.force_login(self.admin)
        respuesta = self.client.post(f'{self.lista}{self.propia.pk}/directiva/nueva/',
                                     {'cargo': 'secretario', 'nombre': 'Marta Rojas',
                                      'telefono': '221234567', 'email': ''})
        self.assertEqual(respuesta.status_code, 302)
        persona = PersonaDirectiva.objects.get(organizacion=self.propia)
        self.assertEqual((persona.cargo, persona.nombre, persona.telefono), ('secretario', 'Marta Rojas', '221234567'))
        self.assertContains(self.client.get(f'{self.lista}{self.propia.pk}/'), 'Marta Rojas')

    def test_cargo_invalido_no_crea(self):
        self.client.force_login(self.admin)
        respuesta = self.client.post(f'{self.lista}{self.propia.pk}/directiva/nueva/',
                                     {'cargo': 'inventado', 'nombre': 'X', 'telefono': '1'})
        self.assertEqual(respuesta.status_code, 200)
        self.assertTrue(respuesta.context['form_directiva'].errors)
        self.assertEqual(PersonaDirectiva.objects.count(), 0)

    def test_funcionario_solo_administra_su_delegacion(self):
        self.client.force_login(self.funcionario)
        self.assertEqual(self.client.post(f'{self.lista}{self.propia.pk}/directiva/nueva/',
                                          {'cargo': 'secretario', 'nombre': 'Marta', 'telefono': '1'}).status_code, 302)
        self.assertEqual(self.client.post(f'{self.lista}{self.ajena.pk}/directiva/nueva/',
                                          {'cargo': 'secretario', 'nombre': 'Intrusa', 'telefono': '1'}).status_code, 403)
        self.assertEqual(PersonaDirectiva.objects.count(), 1)

    def test_editar_y_quitar_persona(self):
        persona = self.persona(self.propia)
        persona.save()
        self.client.force_login(self.admin)
        editar = f'{self.lista}{self.propia.pk}/directiva/{persona.pk}/editar/'
        self.assertEqual(self.client.post(editar, {'cargo': 'presidente', 'nombre': 'Ana Pérez Soto',
                                                   'telefono': '229999999', 'email': ''}).status_code, 302)
        persona.refresh_from_db()
        self.assertEqual((persona.nombre, persona.telefono), ('Ana Pérez Soto', '229999999'))
        self.assertEqual(self.client.get(f'{self.lista}{self.propia.pk}/directiva/{persona.pk}/quitar/').status_code, 405)
        self.assertEqual(self.client.post(f'{self.lista}{self.propia.pk}/directiva/{persona.pk}/quitar/').status_code, 302)
        self.assertEqual(PersonaDirectiva.objects.count(), 0)

    def test_cada_boton_de_quitar_apunta_a_su_dialogo(self):
        self.persona(self.propia, cargo='presidente', nombre='Ana Perez').save()
        self.persona(self.propia, cargo='tesorero', nombre='Luis Soto').save()
        self.client.force_login(self.admin)
        html = self.client.get(f'{self.lista}{self.propia.pk}/').content.decode()
        for persona in PersonaDirectiva.objects.filter(organizacion=self.propia):
            self.assertIn(f'popovertarget="conf-directiva-{persona.pk}"', html)
            self.assertIn(f'<dialog id="conf-directiva-{persona.pk}"', html)

    def test_funcionario_no_edita_ni_quita_directiva_ajena(self):
        persona = self.persona(self.ajena)
        persona.save()
        self.client.force_login(self.funcionario)
        editar = f'{self.lista}{self.ajena.pk}/directiva/{persona.pk}/editar/'
        self.assertEqual(self.client.get(editar).status_code, 403)
        self.assertEqual(self.client.post(editar, {'cargo': 'presidente', 'nombre': 'Intruso',
                                                   'telefono': '1'}).status_code, 403)
        self.assertEqual(self.client.post(
            f'{self.lista}{self.ajena.pk}/directiva/{persona.pk}/quitar/').status_code, 403)
        persona.refresh_from_db()
        self.assertEqual(persona.nombre, 'Ana Pérez')

    def test_la_directiva_se_renderiza_dentro_del_contenido(self):
        self.client.force_login(self.admin)
        html = self.client.get(f'{self.lista}{self.propia.pk}/').content.decode()
        inicio = html.index('<main')
        fin = html.index('</main>')
        self.assertTrue(inicio < html.index('Directiva') < fin,
                        'la tarjeta de la directiva debe quedar dentro de <main>')
        self.assertIn('class="comunitarias-tabla"', html,
                      'la tabla de la directiva debe reusar el apilado móvil del catálogo')

    def test_el_menu_movil_funciona_sin_javascript(self):
        self.client.force_login(self.admin)
        html = self.client.get(f'{self.lista}{self.propia.pk}/').content.decode()
        self.assertIn('class="nav-check"', html,
                      'el menú móvil debe abrirse con un checkbox, no con JavaScript')
        self.assertIn('class="nav-toggle" for="nav-menu"', html)
        self.assertNotIn('nav.js', html)
