/* Comportamiento público del controlador de pestañas de la Ficha de seguimiento
   (actividades/static/actividades/solicitud-detalle.js) sobre un DOM mínimo. */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const FUENTE = fs.readFileSync(__dirname + '/../static/actividades/solicitud-detalle.js', 'utf8');

/* DOM mínimo: atributos, hijos, ocultamiento, listeners con propagación y foco. */
function coincide(elemento, selector) {
  return selector.split(',').map((parte) => parte.trim()).some((parte) => {
    if (parte.startsWith('.')) return elemento.clases.includes(parte.slice(1));
    if (parte.startsWith('[')) {
      const [nombre, valor] = parte.slice(1, -1).split('=');
      if (!(nombre in elemento.attrs)) return false;
      return valor === undefined || elemento.attrs[nombre] === valor.replace(/"/g, '');
    }
    return elemento.tag === parte;
  });
}

let contador = 0;
function elemento(tag, clases = []) {
  contador += 1;
  const nodo = {
    tag, clases: clases.slice(), children: [], parent: null, hidden: false,
    attrs: {}, handlers: {}, focos: 0, preventidos: 0,
    get id() { return this.attrs.id; },
    set id(valor) { this.attrs.id = valor; },
    setAttribute(k, v) { this.attrs[k] = String(v); },
    getAttribute(k) { return k in this.attrs ? this.attrs[k] : null; },
    removeAttribute(k) { delete this.attrs[k]; },
    hasAttribute(k) { return k in this.attrs; },
    classList: {
      toggle() {}, contains() { return false; },
    },
    appendChild(hijo) { hijo.parent = this; this.children.push(hijo); return hijo; },
    append(...hijos) { hijos.forEach((hijo) => this.appendChild(hijo)); },
    querySelectorAll(selector) {
            const encontrados = [];
      const recorrer = (nodo) => nodo.children.forEach((hijo) => {
        if (coincide(hijo, selector)) encontrados.push(hijo);
        recorrer(hijo);
      });
      recorrer(this);
      return encontrados;
    },
    querySelector(selector) { return this.querySelectorAll(selector)[0] || null; },
    matches(selector) { return coincide(this, selector); },
    closest(selector) {
      let actual = this;
      while (actual) {
        if (coincide(actual, selector)) return actual;
        actual = actual.parent;
      }
      return null;
    },
    addEventListener(tipo, fn) { (this.handlers[tipo] = this.handlers[tipo] || []).push(fn); },
    fire(tipo, destino = this, extra = {}) {
      const evento = { target: destino, key: null, ...extra };
      evento.preventDefault = () => { evento.prevented = true; nodo.preventidos += 1; };
      for (let nodo = destino; nodo; nodo = nodo.parent) {
        (nodo.handlers[tipo] || []).forEach((fn) => fn(evento));
      }
      return evento;
    },
    focus() { this.focos += 1; },
  };
  return nodo;
}

/* Ficha estándar: tres pestañas y sus paneles, el segundo con errores enviados opcional. */
function ficha({ errores = false, hash = '' } = {}) {
  const raiz = elemento('div');
  raiz.attrs['data-pestanas'] = '';
  const lista = elemento('div', ['detalle-pestanas-lista']);
  const paneles = [];
  const enlaces = [];
  for (const destino of ['actualizar-avance', 'reasignar-compromiso', 'reprogramar-compromiso']) {
    const enlace = elemento('a');
    enlace.attrs.href = `#${destino}`;
    const panel = elemento('div');
    panel.attrs.id = destino;
    lista.appendChild(enlace);
    raiz.appendChild(panel);
    enlaces.push(enlace);
    paneles.push(panel);
  }
  if (errores) {
    const listaErrores = elemento('ul', ['errorlist']);
    paneles[1].appendChild(listaErrores);
  }
  raiz.appendChild(lista);
  const porId = Object.fromEntries(paneles.map((panel) => [panel.attrs.id, panel]));
  const document = {
    querySelector: (selector) => (coincide(raiz, selector) ? raiz : null),
    getElementById: (id) => porId[id] || null,
    listeners: {},
    addEventListener(tipo, fn) { (this.listeners[tipo] = this.listeners[tipo] || []).push(fn); },
    disparar(tipo, extra = {}) { (this.listeners[tipo] || []).forEach((fn) => fn(extra)); },
  };
  const ubicacion = { hash };
  const window = {
    location: ubicacion,
    listeners: {},
    addEventListener(tipo, fn) { (this.listeners[tipo] = this.listeners[tipo] || []).push(fn); },
    disparar(tipo) { (this.listeners[tipo] || []).forEach((fn) => fn()); },
  };
  vm.runInNewContext(FUENTE, { document, window });
  return { raiz, lista, enlaces, paneles, document, window, ubicacion };
}

const ocultos = (escenario) => escenario.paneles.map((panel) => panel.hidden);
const seleccionadas = (escenario) =>
  escenario.enlaces.filter((enlace) => enlace.attrs['aria-selected'] === 'true').length;

/* Progreso por defecto: «Actualizar avance» activa, una sola visible. */
{
  const esc = ficha();
  assert.deepEqual(ocultos(esc), [false, true, true], 'only the progress pane is visible');
  assert.equal(seleccionadas(esc), 1, 'exactly one tab is selected');
  assert.equal(esc.enlaces[0].attrs['aria-selected'], 'true');
  /* Los roles de pestaña solo existen cuando JavaScript habilita las pestañas. */
  assert.equal(esc.lista.attrs.role, 'tablist');
  esc.enlaces.forEach((enlace, indice) => {
    assert.equal(enlace.attrs.role, 'tab');
    assert.equal(enlace.attrs['aria-controls'], esc.paneles[indice].attrs.id);
    assert.equal(enlace.attrs.tabindex, indice === 0 ? '0' : '-1');
    esc.paneles.forEach((panel, j) => {
      if (panel.parent === esc.raiz) panel.attrs.role = panel.attrs.role;
    });
  });
  esc.paneles.forEach((panel, indice) => {
    assert.equal(panel.attrs.role, 'tabpanel');
    assert.equal(panel.attrs['aria-labelledby'], esc.enlaces[indice].id);
  });
  /* Un clic en la segunda pestaña cambia el panel sin cancelar el ancla nativa. */
  const evento = esc.lista.fire('click', esc.enlaces[1]);
  assert.notEqual(evento.prevented, true, 'the anchor default is never cancelled');
  assert.deepEqual(ocultos(esc), [true, false, true]);
  assert.equal(esc.enlaces[1].attrs['aria-selected'], 'true');
}

/* Teclado: flechas con ciclo, Inicio/Fin, foco móvil en la pestaña. */
{
  const esc = ficha();
  esc.lista.fire('keydown', esc.enlaces[0], { key: 'ArrowRight' });
  assert.deepEqual(ocultos(esc), [true, false, true]);
  assert.equal(esc.enlaces[1].focos, 1, 'ArrowRight moves focus to the new tab');
  esc.lista.fire('keydown', esc.enlaces[1], { key: 'ArrowRight' });
  assert.deepEqual(ocultos(esc), [true, true, false]);
  esc.lista.fire('keydown', esc.enlaces[2], { key: 'ArrowRight' });
  assert.deepEqual(ocultos(esc), [false, true, true], 'ArrowRight wraps to the first tab');
  esc.lista.fire('keydown', esc.enlaces[0], { key: 'ArrowLeft' });
  assert.deepEqual(ocultos(esc), [true, true, false], 'ArrowLeft wraps to the last tab');
  esc.lista.fire('keydown', esc.enlaces[2], { key: 'Home' });
  assert.deepEqual(ocultos(esc), [false, true, true]);
  esc.lista.fire('keydown', esc.enlaces[0], { key: 'End' });
  assert.deepEqual(ocultos(esc), [true, true, false]);
  /* Otras teclas no hacen nada. */
  const antes = ocultos(esc);
  esc.lista.fire('keydown', esc.enlaces[2], { key: 'Enter' });
  assert.deepEqual(ocultos(esc), antes);
}

/* Un formulario enlazado con errores abre su pestaña sin robar el foco. */
{
  const esc = ficha({ errores: true });
  assert.deepEqual(ocultos(esc), [true, false, true],
    'the pane holding the bound errors is opened');
  assert.equal(esc.enlaces[1].focos, 0, 'opening the error pane does not steal focus');
}

/* Un enlace profundo elige otra pestaña. */
{
  const otro = ficha({ hash: '#reprogramar-compromiso' });
  assert.deepEqual(ocultos(otro), [true, true, false], 'a deep link opens its pane');
  /* Un ancla fuera de las pestañas conserva el progreso por defecto. */
  const historial = ficha();
  historial.ubicacion.hash = '#historial-seguimiento';
  assert.deepEqual(ocultos(historial), [false, true, true]);
  /* Los errores mandan sobre el enlace profundo: los datos enviados no se pierden. */
  const conf = ficha({ errores: true, hash: '#actualizar-avance' });
  assert.deepEqual(ocultos(conf), [true, false, true],
    'bound errors win over a deep link so the sent data stays visible');
  /* El navegador emite hashchange en Window, no en Document. */
  const cambio = ficha();
  cambio.ubicacion.hash = '#reasignar-compromiso';
  cambio.window.disparar('hashchange');
  assert.deepEqual(ocultos(cambio), [true, false, true]);
}

/* Con una sola pestaña el controlador sigue funcionando sin ocultar nada raro. */
{
  const raiz = elemento('div');
  raiz.attrs['data-pestanas'] = '';
  const lista = elemento('div', ['detalle-pestanas-lista']);
  const enlace = elemento('a');
  enlace.attrs.href = '#actualizar-avance';
  const panel = elemento('div');
  panel.attrs.id = 'actualizar-avance';
  lista.appendChild(enlace);
  raiz.appendChild(panel);
  raiz.appendChild(lista);
  const document = {
    querySelector: (selector) => (coincide(raiz, selector) ? raiz : null),
    getElementById: (id) => (id === 'actualizar-avance' ? panel : null),
    addEventListener() {},
  };
  vm.runInNewContext(FUENTE, { document, window: { location: { hash: '' }, addEventListener() {} } });
  assert.equal(panel.hidden, false, 'a single tab stays visible');
  assert.equal(enlace.attrs.role, 'tab');
  assert.equal(enlace.attrs['aria-selected'], 'true');
}

/* Guardas: sin tarjeta de pestañas o con enlace sin panel no hay fallo. */
{
  const document = { querySelector: () => null, getElementById: () => null, addEventListener() {} };
  vm.runInNewContext(FUENTE, { document, window: { location: { hash: '' } } });
}
{
  const raiz = elemento('div');
  raiz.attrs['data-pestanas'] = '';
  const lista = elemento('div', ['detalle-pestanas-lista']);
  const enlace = elemento('a');
  enlace.attrs.href = '#sin-panel';
  lista.appendChild(enlace);
  raiz.appendChild(lista);
  const document = {
    querySelector: (selector) => (coincide(raiz, selector) ? raiz : null),
    getElementById: () => null,
    addEventListener() {},
  };
  vm.runInNewContext(FUENTE, { document, window: { location: { hash: '' } } });
  assert.equal(enlace.attrs.role, undefined,
    'a link whose pane is missing keeps its native behaviour');
}

console.log('PASS: ficha tabs — progress default, one visible pane, roles on JS only, '
  + 'click/hash/errors, keyboard roving, guards');
