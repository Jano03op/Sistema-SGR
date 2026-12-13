from html.parser import HTMLParser
from urllib.parse import parse_qs, urlsplit

from django.urls import reverse

from cuentas.validadores import Rol
from .base import BaseActividades, HOY, crear_usuario


class _Controles(HTMLParser):
    def __init__(self, respuesta):
        super().__init__()
        self.atributos = []
        self.feed(respuesta.content.decode(respuesta.charset))

    def handle_starttag(self, tag, attrs):
        self.atributos.append((tag, dict(attrs)))

    def valores(self, tag, nombre):
        return [attrs for tipo, attrs in self.atributos if tipo == tag and attrs.get('name') == nombre]


class DespachoRevisionTests(BaseActividades):
    def setUp(self):
        self.cola = reverse('actividades:cola_validacion')
        self.client.force_login(self.delegado)

    def test_seleccion_inicial_y_ficha_sin_evidencia(self):
        pendiente = self.crear_actividad(descripcion='Pendiente con evidencia')
        self.crear_evidencia(pendiente)
        asignada = self.crear_actividad(descripcion='Asignada sin evidencia', asignada_por=self.delegado)
        respuesta = self.client.get(self.cola)
        self.assertEqual(respuesta.context['actividad'].pk, pendiente.pk)
        seguimiento = self.client.get(self.cola, {'estado': 'seguimiento'})
        self.assertEqual(seguimiento.context['actividad'].pk, asignada.pk)
        ficha = seguimiento.content.decode().split('<article id="revision-detalle"', 1)[1]
        self.assertIn('Evidencia no disponible', ficha)
        self.assertIn('Ver historial', ficha)
        self.assertNotIn('Ver contacto', ficha)
        self.assertNotIn('revision-contacto', ficha)
        self.assertNotIn('data-revision-atajos', respuesta.content.decode())
        self.assertIn('class="revision-meta-vacio">Sin territorio', ficha)
        self.assertContains(seguimiento, 'class="revision-mesa revision-despacho"')
        self.assertNotIn(f'#{asignada.pk}</span>', respuesta.content.decode())

    def test_tipo_de_registro_distingue_actividad_compromiso_y_cierre(self):
        from actividades.models import Actividad
        from actividades.solicitudes import Solicitud

        actividad = self.crear_actividad(descripcion='Gestión ordinaria')
        self.crear_evidencia(actividad)
        cierre = self.crear_actividad(descripcion='Cierre de compromiso de beneficio', origen=Actividad.Origen.BENEFICIO)
        self.crear_evidencia(cierre)
        compromiso = self.crear_actividad(descripcion='Compromiso del Tubo')
        self.crear_evidencia(compromiso)
        Solicitud.objects.create(funcionario=self.funcionario, creador=self.funcionario, item=self.item,
                                 descripcion='Compromiso del Tubo', contacto='Vecina',
                                 fecha_limite=HOY, estado=Solicitud.Estado.REALIZADO,
                                 actividad=compromiso, revision=2)
        respuesta = self.client.get(self.cola, {'actividad': compromiso.pk})
        fila = respuesta.content.decode().split('class="revision-filas"', 1)[1].split('</section>', 1)[0]
        self.assertIn('<span class="revision-tipo">Actividad</span>', fila)
        self.assertIn('<span class="revision-tipo revision-tipo--cierre">Cierre</span>', fila)
        self.assertIn('<span class="revision-tipo revision-tipo--compromiso">Compromiso</span>', fila)
        ficha = respuesta.content.decode().split('<article id="revision-detalle"', 1)[1]
        self.assertIn('revision-tipo revision-tipo--compromiso', ficha)
        self.assertIn('>Compromiso</span>', ficha)

    def test_metadatos_leen_el_contacto_declarado(self):
        for nombre, telefono, texto in (
            ('Contacto de la ficha', '123456789', 'Contacto de la ficha · 123456789'),
            ('   ', '123456789', '123456789'),
            ('', '', '<span class="revision-meta-vacio">Sin persona de contacto</span>'),
        ):
            with self.subTest(nombre=nombre, telefono=telefono):
                actividad = self.crear_actividad(contacto=nombre, telefono=telefono)
                respuesta = self.client.get(self.cola, {'actividad': actividad.pk})
                self.assertContains(respuesta, f'<dt>Persona de contacto</dt><dd>{texto}</dd>')
                self.assertNotContains(respuesta, 'Ver contacto')

    def test_busqueda_no_ocupa_espacio_con_un_boton(self):
        respuesta = self.client.get(self.cola)
        filtro = respuesta.content.decode().split('class="revision-barra"', 1)[1].split('class="revision-filas"', 1)[0]
        self.assertIn('class="revision-busqueda-icono"', filtro)
        self.assertIn('type="search" name="q"', filtro)
        self.assertIn('<option value="">Todos</option>', filtro)
        self.assertNotIn('>Buscar</button>', filtro)
        self.assertNotIn('Funcionario: todos', filtro)

    def test_filtro_de_funcionario_muestra_todos_y_conserva_la_seleccion(self):
        self.crear_evidencia(self.crear_actividad())
        respuesta = self.client.get(self.cola, {'responsable': self.funcionario.pk})
        contenido = respuesta.content.decode()
        opciones = contenido.split('name="responsable"', 1)[1].split('</select>', 1)[0]
        self.assertIn('<option value="">Todos</option>', opciones)
        self.assertNotIn('Funcionario: todos', opciones)
        self.assertIn(f'<option value="{self.funcionario.pk}" selected>', opciones)

    def test_fila_solicitada_y_mensaje_quedan_fuera_del_flujo_del_panel(self):
        actividades = [self.crear_actividad(descripcion=f'Aviso {i}') for i in range(3)]
        for actividad in actividades:
            self.crear_evidencia(actividad).aprobar(self.delegado)
        seleccionada = actividades[1]
        guardado = self.client.post(reverse('actividades:revisar_puntaje', args=[seleccionada.pk]),
                                    {'revision': 1, 'puntuar': 'no', 'mesa': '1'}, follow=True)
        self.assertEqual(guardado.context['actividad'], seleccionada)
        self.assertContains(guardado, f'<p class="revision-codigo">{seleccionada.codigo}</p>')
        self.assertContains(guardado, 'swal-pila--flotante')
        self.assertContains(guardado, 'data-feedback-close', count=1)
        self.assertContains(guardado, 'role="status"', count=1)
        self.assertNotContains(guardado, 'aria-live=')

    def test_triaje_cuenta_con_busqueda_y_responsable_en_toda_la_cola(self):
        otra = crear_usuario('otra@example.com', Rol.FUNCIONARIO, self.delegacion, self.cargo)
        primera = self.crear_actividad(descripcion='Inspección Norte')
        self.crear_evidencia(primera)
        segunda = self.crear_actividad(descripcion='Inspección Norte aprobada')
        self.crear_evidencia(segunda).aprobar(self.delegado)
        self.crear_evidencia(self.crear_actividad(funcionario=otra, descripcion='Inspección Norte ajena al filtro'))
        self.crear_evidencia(self.crear_actividad(descripcion='Visita Sur'))
        respuesta = self.client.get(self.cola, {'estado': 'evidencia', 'responsable': self.funcionario.pk, 'q': 'Norte'})
        self.assertEqual([a.pk for a in respuesta.context['pagina']], [primera.pk])
        self.assertContains(respuesta, 'Todas <span>2</span>')
        self.assertContains(respuesta, 'Por verificar <span>1</span>')
        self.assertContains(respuesta, 'Puntaje pendiente <span>1</span>')
        self.assertContains(respuesta, f'estado=puntaje&amp;q=Norte&amp;responsable={self.funcionario.pk}')
        self.assertContains(respuesta, 'name="responsable"')

    def test_contacto_incompleto_avisa_y_deshabilita_solo_puntua(self):
        actividad = self.crear_actividad(contacto='  ', telefono='')
        self.crear_evidencia(actividad).aprobar(self.delegado)
        respuesta = self.client.get(self.cola, {'estado': 'puntaje'})
        self.assertContains(respuesta, 'Falta contacto')
        self.assertContains(respuesta, 'Faltan el nombre y el teléfono de contacto.')
        self.assertContains(respuesta, 'Puntaje asignado a:')
        self.assertNotContains(respuesta, 'revision-ayuda')
        self.assertNotContains(respuesta, 'La persona atendida no recibe el puntaje')
        controles = {i['value']: i for i in _Controles(respuesta).valores('input', 'puntuar') if 'value' in i}
        self.assertIn('disabled', controles['si'])
        self.assertNotIn('disabled', controles['no'])

    def test_guardar_y_siguiente_avanza_al_cruzar_pagina_sin_perder_filtros(self):
        actividades = [self.crear_actividad(descripcion=f'Despacho {i}') for i in range(21)]
        for actividad in actividades:
            self.crear_evidencia(actividad).aprobar(self.delegado)
        actual, siguiente = actividades[-2:]
        filtros = {'estado': 'puntaje', 'q': 'Despacho', 'responsable': self.funcionario.pk}
        respuesta = self.client.get(self.cola, {'actividad': actual.pk, **filtros})
        self.assertContains(respuesta, 'Guardar y siguiente')
        avance, = _Controles(respuesta).valores('button', 'continuar')
        self.assertEqual(avance.get('form'), 'revision-puntaje-form')
        self.assertContains(respuesta, '<footer class="revision-detalle-footer">')
        self.assertContains(respuesta, 'id="revision-puntaje-form"')
        self.assertContains(respuesta, 'class="revision-form revision-puntaje-form"')
        url = reverse('actividades:revisar_puntaje', args=[actual.pk])
        guardado = self.client.post(url, {'revision': 1, 'puntuar': 'no', 'mesa': '1', 'continuar': avance['value']}, follow=True)
        destino, codigo = guardado.redirect_chain[0]
        self.assertEqual(codigo, 302)
        self.assertEqual(urlsplit(destino).path, self.cola)
        self.assertEqual(parse_qs(urlsplit(destino).query), {
            **{key: [str(value)] for key, value in filtros.items()},
            'actividad': [str(siguiente.pk)], 'pagina': ['1'],
        })
        self.assertEqual(guardado.context['actividad'], siguiente)
        self.assertEqual(len(guardado.context['pagina']), 20)
        self.assertContains(guardado, 'Decisión de puntaje registrada.')
        guardada = self.client.get(self.cola, {'actividad': actual.pk})
        self.assertContains(guardada, 'Decisión guardada: No puntúa')
