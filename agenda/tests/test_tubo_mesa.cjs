/* Public DOM interactions for the progressive disclosure controller.
   Two served variants share the controller: the Tubo seguimiento drawer is a
   native <dialog> (overlay) and the legacy sections keep the old <aside>. */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');

/* Coincidencia mínima de selectores para el DOM de prueba: clase, atributo o etiqueta. */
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

class Element {
  constructor(tag, clases = []) {
    this.tag = tag;
    this.clases = clases.slice();
    this.parent = null;
    this.children = [];
    this.hidden = true;
    this.attrs = {};
    this.handlers = {};
    this.dataset = {};
    this.classList = {
      toggle: (nombre, activo) => {
        const presente = this.clases.includes(nombre);
        const debe = activo === undefined ? !presente : Boolean(activo);
        if (debe && !presente) this.clases.push(nombre);
        if (!debe && presente) this.clases.splice(this.clases.indexOf(nombre), 1);
        return debe;
      },
      contains: (nombre) => this.clases.includes(nombre),
    };
  }
  get parentElement() { return this.parent; }
  append(...hijos) {
    hijos.forEach((hijo) => { hijo.parent = this; this.children.push(hijo); });
    return this;
  }
  setAttribute(k, v) { this.attrs[k] = v; }
  replaceChildren(...nodos) { this.children = []; this.append(...nodos); }
  getAttribute(k) { return this.attrs[k]; }
  hasAttribute(k) { return k in this.attrs; }
  addEventListener(k, fn) { this.handlers[k] = fn; }
  focus(opciones) { this.focused = true; this.focusOptions = opciones || null; }
  /* Geometría opcional: solo la fija el escenario apilado; el resto vale cero. */
  getBoundingClientRect() { return this.rect || { top: 0, bottom: 0, left: 0, right: 0, width: 0, height: 0 }; }
  matches(selector) { return coincide(this, selector); }
  closest(selector) {
    let actual = this;
    while (actual) {
      if (coincide(actual, selector)) return actual;
      actual = actual.parent;
    }
    return null;
  }
  querySelector(selector) { return this.querySelectorAll(selector)[0] || null; }
  querySelectorAll(selector) {
    const encontrados = [];
    const recorrer = (nodo) => nodo.children.forEach((hijo) => {
      if (coincide(hijo, selector)) encontrados.push(hijo);
      recorrer(hijo);
    });
    recorrer(this);
    return encontrados;
  }
  fire(tipo, target, extra = {}) {
    const evento = { target: target || this, prevented: false, ...extra };
    evento.preventDefault = () => { evento.prevented = true; };
    if (this.handlers[tipo]) this.handlers[tipo](evento);
    return evento;
  }
  click(target) { return this.fire('click', target); }
}

/* Fila del seguimiento: botón nativo de selección, título de texto, texto y enlaces. */
function crearFila(seccion, ficha) {
  const tr = new Element('tr');
  const celda = new Element('td');
  const boton = new Element('button', ['tubo-select']);
  boton.dataset.ficha = ficha;
  boton.attrs = { 'aria-controls': 'tubo-ficha', 'aria-pressed': 'false' };
  const tituloSinJS = new Element('strong', ['tubo-titulo-sin-js']);
  const texto = new Element('small', ['tubo-meta']);
  const enlace = new Element('a', ['tubo-enlace', 'tubo-abrir-fila']);
  celda.append(boton, tituloSinJS, texto, enlace);
  tr.append(celda);
  seccion.append(tr);
  return { tr, boton, tituloSinJS, texto, enlace };
}

function crearHistorico(filasFichas) {
  const historico = new Element('section', ['tubo-historico']);
  const tablaHistorica = new Element('table', ['tubo-detalle']);
  const cuerpoHistorico = new Element('tbody');
  historico.append(tablaHistorica);
  tablaHistorica.append(cuerpoHistorico);
  return { historico, filaHistorica: crearFila(cuerpoHistorico, filasFichas) };
}

class Template { constructor() { this.content = { cloneNode: () => ({}) }; } }

/* ==================================================================== *
 * Cajón nativo del seguimiento: <dialog> con showModal y evento close.  *
 * ==================================================================== */
{
  const panel = new Element('dialog', ['tubo-ficha']);
  panel.open = false;
  const content = new Element('div', ['tubo-ficha-contenido']);
  const close = new Element('button', ['tubo-ficha-cerrar']);
  close.attrs.id = 'tubo-ficha-cerrar';
  panel.append(new Element('h3'), close, content);
  panel.showModal = () => { assert.ok(!panel.open, 'showModal requires a closed dialog'); panel.open = true; };
  panel.close = () => { panel.open = false; panel.fire('close'); };

  const seguimiento = new Element('section', ['seguimiento']);
  const tabla = new Element('table', ['tubo-detalle']);
  const cuerpo = new Element('tbody');
  seguimiento.append(tabla);
  tabla.append(cuerpo);
  const filas = [crearFila(cuerpo, 'tubo-ficha-1'), crearFila(cuerpo, 'tubo-ficha-2')];
  const { historico, filaHistorica } = crearHistorico('actividad-ficha-9');
  const botones = [...filas.map((fila) => fila.boton), filaHistorica.boton];

  const templates = {
    'tubo-ficha-1': new Template(),
    'tubo-ficha-2': new Template(),
    'actividad-ficha-9': new Template(),
  };
  let seleccionTexto = '';
  const desplazamientos = [];
  const document = {
    getElementById: (id) => (id === 'tubo-ficha' ? panel : id === 'tubo-ficha-cerrar' ? close : templates[id]),
    querySelectorAll: () => botones,
  };
  vm.runInNewContext(fs.readFileSync(__dirname + '/../static/agenda/tubo-mesa.js', 'utf8'), {
    document, HTMLTemplateElement: Template, URLSearchParams,
    window: {
      innerHeight: 844,
      matchMedia: () => ({ matches: true }),
      getSelection: () => ({ toString: () => seleccionTexto }),
      scrollBy: (opciones) => desplazamientos.push({ ...opciones }),
    },
  });

  assert.equal(panel.hidden, true, 'drawer starts closed');
  /* El cajón nativo no necesita el marcado heredado de panel enfocable. */
  assert.equal(panel.attrs.tabindex, undefined, 'the native dialog is not marked focusable by the controller');

  /* El control nativo se revela y el título duplicado se oculta. */
  filas.forEach((fila) => {
    assert.equal(fila.boton.hidden, false, 'selection button is revealed with JavaScript');
    assert.equal(fila.tituloSinJS.hidden, true, 'plain title duplicate is hidden when the button exists');
  });

  /* Un clic en texto anidado de la fila abre el cajón, sin desplazar la página
     (el overlay es fijo: la vista apilada ya no revela nada por scroll). */
  filas[0].tr.click(filas[0].texto);
  assert.equal(panel.open, true, 'row click opens the native drawer with showModal');
  assert.equal(panel.hidden, false, 'the served hidden attribute is cleared when opening');
  assert.equal(filas[0].boton.attrs['aria-pressed'], 'true');
  assert.equal(filas[0].tr.classList.contains('tubo-seleccionada'), true);
  assert.deepEqual(desplazamientos, [], 'the fixed drawer never scrolls the page');
  assert.equal(panel.scrollTop === undefined || panel.scrollTop === 0, true, 'drawer starts at the top');
  assert.equal(panel.focused, undefined, 'row click does not steal focus inside the harness');

  /* Los enlaces de la fila conservan su comportamiento nativo. */
  const enlaceAbierto = filas[0].tr.click(filas[0].enlace);
  assert.equal(enlaceAbierto.prevented, false, 'row click leaves the link default intact');
  assert.equal(panel.open, true, 'clicking a link does not toggle the drawer');
  assert.equal(filas[0].boton.attrs['aria-pressed'], 'true');
  const enlaceOtraFila = filas[1].tr.click(filas[1].enlace);
  assert.equal(enlaceOtraFila.prevented, false);
  assert.equal(filas[1].boton.attrs['aria-pressed'], 'false', 'a link in another row does not select it');

  /* El botón nativo sigue funcionando y no se alterna dos veces. */
  filas[0].boton.click();
  assert.equal(panel.open, false, 'clicking the selected activity closes the drawer');
  assert.equal(panel.hidden, true, 'the close event restores the served hidden state');
  assert.equal(filas[0].boton.attrs['aria-pressed'], 'false');
  assert.equal(filas[0].boton.focused, true, 'closing returns focus to the selection button');
  filas[0].boton.click();
  assert.equal(panel.open, true);
  const eventoBoton = filas[0].tr.click(filas[0].boton);
  assert.equal(eventoBoton.prevented, false, 'the selection button keeps its default click behaviour');
  assert.equal(panel.open, true, 'a click on the selection button does not select twice');

  /* Cambiar de fila reemplaza el contenido y lo devuelve al inicio. */
  panel.scrollTop = 240;
  filas[1].tr.click(filas[1].texto);
  assert.equal(panel.scrollTop, 0, 'switching rows starts the new drawer at the top');
  assert.equal(filas[0].boton.attrs['aria-pressed'], 'false');
  assert.equal(filas[0].tr.classList.contains('tubo-seleccionada'), false);
  assert.equal(filas[1].boton.attrs['aria-pressed'], 'true');

  /* Arrastrar texto para seleccionarlo no abre ni cierra. */
  seleccionTexto = 'texto elegido';
  filas[0].tr.click(filas[0].texto);
  assert.equal(filas[0].boton.attrs['aria-pressed'], 'false', 'text selection does not toggle the drawer');
  seleccionTexto = '';

  /* El botón × rotulado cierra y devuelve el foco. */
  close.click();
  assert.equal(panel.open, false);
  assert.equal(panel.hidden, true);
  assert.equal(filas[1].boton.attrs['aria-pressed'], 'false');
  assert.equal(filas[1].boton.focused, true, 'close returns keyboard focus');

  /* Escape cierra el cajón y devuelve el foco a la fila elegida. */
  filas[0].tr.click(filas[0].texto);
  panel.fire('keydown', panel, { key: 'Escape' });
  assert.equal(panel.open, false);
  assert.equal(filas[0].boton.focused, true);
  filas[0].tr.click(filas[0].texto);
  filas[0].boton.fire('keydown', filas[0].boton, { key: 'Escape' });
  assert.equal(panel.open, false, 'Escape from the selection button closes the drawer');
  assert.equal(filas[0].boton.focused, true);

  /* Clic en el respaldo (backdrop) del cajón nativo: cierra. */
  filas[0].tr.click(filas[0].texto);
  panel.click(panel);
  assert.equal(panel.open, false, 'a backdrop click closes the native drawer');
  assert.equal(filas[0].boton.attrs['aria-pressed'], 'false');
  filas[0].tr.click(filas[0].texto);
  panel.click(filas[0].texto);
  assert.equal(panel.open, true, 'a click on the drawer content does not close it');
  close.click();

  /* El histórico no responde al clic de fila: conserva su botón. */
  filaHistorica.tr.click(filaHistorica.texto);
  assert.equal(panel.open, false, 'historical rows keep button-only selection');
  filaHistorica.boton.click();
  assert.equal(panel.open, true, 'historical rows still select with their button');
  assert.equal(filas[1].boton.attrs['aria-pressed'], 'false', 'the previous row is cleared');
  close.click();

  /* En escritorio el cajón nativo tampoco mueve la página ni el foco. */
  filas[1].tr.click(filas[1].texto);
  assert.equal(panel.open, true, 'any width opens the same drawer');
  assert.deepEqual(desplazamientos, [], 'no viewport is ever scrolled for the native drawer');
  close.click();

  console.log('PASS: native dialog drawer, reveal without scroll, links, history, close/Escape/backdrop/focus');
}

/* ==================================================================== *
 * Paneles heredados (aside): comportamiento previo intacto, incluida la *
 * revelación apilada bajo la cabecera fija medida.                      *
 * ------------------------------------------------------------------ *
 * Vista apilada (<= 1150 px): el resumen queda debajo del listado y muy
 * por debajo del viewport, como en la medición real a 390x844 (resumen en
 * y=1431 px, viewport de 844 px). Al abrirlo o cambiarlo, el controlador
 * debe llevarlo a la vista bajo la cabecera fija real y, cuando la
 * apertura llega por teclado, dejar el foco dentro del resumen.
 * ==================================================================== */
const fuente = fs.readFileSync(__dirname + '/../static/agenda/tubo-mesa.js', 'utf8');
const HOLGURA = 12;

function escenario({ apilada = true, alto = 844, cabecera = 57, resumen = 1431,
  cabeceraFija = true, etiquetable = true, desplazar = true } = {}) {
  const panel = new Element('aside', ['tubo-ficha']);
  panel.hidden = true;
  panel.rect = { top: resumen, bottom: resumen + 900, height: 900 };
  /* El panel arranca sin tabindex: se lo marca el propio controlador. */
  if (!etiquetable) panel.setAttribute = undefined;
  const close = new Element('button', ['btn', 'sec']);
  close.attrs.id = 'tubo-ficha-cerrar';
  const content = new Element('div', ['tubo-ficha-contenido']);
  panel.append(new Element('h3'), close, content);

  const seccion = new Element('section', ['seguimiento']);
  const cuerpo = new Element('tbody');
  const tabla = new Element('table', ['tubo-detalle']);
  seccion.append(tabla);
  tabla.append(cuerpo);
  const filas = [crearFila(cuerpo, 'tubo-ficha-1'), crearFila(cuerpo, 'tubo-ficha-2')];

  const { historico, filaHistorica } = crearHistorico('actividad-ficha-9');

  const plantillas = {
    'tubo-ficha-1': new Template(),
    'tubo-ficha-2': new Template(),
    'actividad-ficha-9': new Template(),
  };
  const fija = new Element('header', ['delegado-header']);
  fija.rect = { top: 0, bottom: cabecera, height: cabecera };
  const desplazamientos = [];
  const documento = {
    getElementById: (id) => (id === 'tubo-ficha' ? panel : id === 'tubo-ficha-cerrar' ? close : plantillas[id]),
    querySelector: (selector) => (selector === '.delegado-header' && cabeceraFija ? fija : null),
    querySelectorAll: () => [filas[0].boton, filas[1].boton, filaHistorica.boton],
  };
  const ventana = {
    innerHeight: alto,
    matchMedia: (consulta) => ({ media: consulta, matches: apilada }),
    getSelection: () => ({ toString: () => '' }),
  };
  /* Copia al ámbito de la prueba: el objeto original nace en el contexto `vm`. */
  if (desplazar) ventana.scrollBy = (opciones) => desplazamientos.push({ ...opciones });
  vm.runInNewContext(fuente, { document: documento, HTMLTemplateElement: Template, window: ventana });
  return { panel, close, content, filas, filaHistorica, desplazamientos };
}

const revelarBajoCabecera = (top, cabecera) => ({ top: top - (cabecera + HOLGURA), left: 0, behavior: 'auto' });

/* RED: el clic de fila a 390x844 dejaba el resumen (top 1431 px) fuera de la vista. */
{
  const esc = escenario();
  esc.filas[0].tr.click(esc.filas[0].texto);
  assert.equal(esc.panel.hidden, false, 'narrow: row click opens the summary');
  assert.deepEqual(esc.desplazamientos, [revelarBajoCabecera(1431, 57)],
    'narrow: the new summary is brought into view below the 57 px sticky header');
  assert.equal(esc.filas[0].boton.focused, undefined, 'narrow row click does not steal focus');
  assert.equal(esc.panel.scrollTop === undefined || esc.panel.scrollTop === 0, true,
    'the summary still starts at its own top');
}

/* La cabecera se mide: con el envoltorio de 101 px el revelado baja otros 44 px. */
{
  const esc = escenario({ cabecera: 101 });
  esc.filas[0].tr.click(esc.filas[0].texto);
  assert.deepEqual(esc.desplazamientos, [revelarBajoCabecera(1431, 101)],
    'narrow: the measured sticky header height decides the final scroll offset');
}

/* Otros roles no tienen cabecera fija: el resumen se alinea al borde del viewport. */
{
  const esc = escenario({ cabeceraFija: false });
  esc.filas[0].tr.click(esc.filas[0].texto);
  assert.deepEqual(esc.desplazamientos, [revelarBajoCabecera(1431, 0)],
    'narrow without a sticky header the summary reaches the top of the viewport');
}

/* Apertura por teclado: el foco llega al resumen sin volver a desplazar la página. */
{
  const esc = escenario();
  const evento = esc.filas[0].boton.fire('click', esc.filas[0].boton, { detail: 0 });
  assert.equal(evento.prevented, false, 'the native selection button keeps its default click');
  assert.equal(esc.panel.hidden, false);
  assert.deepEqual(esc.desplazamientos, [revelarBajoCabecera(1431, 57)],
    'narrow keyboard selection reveals the summary once');
  assert.equal(esc.panel.focused, true, 'narrow keyboard selection moves focus to the summary');
  assert.equal(esc.panel.focusOptions && esc.panel.focusOptions.preventScroll, true,
    'the focus transfer does not scroll again');
  /* Cerrar devuelve el foco a la selección. */
  esc.close.click();
  assert.equal(esc.panel.hidden, true);
  assert.equal(esc.filas[0].boton.focused, true, 'close returns focus to the selection button');
  /* Escape desde el panel enfocado también vuelve al botón elegido. */
  esc.filas[0].boton.fire('click', esc.filas[0].boton, { detail: 0 });
  esc.panel.fire('keydown', esc.panel, { key: 'Escape' });
  assert.equal(esc.panel.hidden, true, 'Escape from the focused summary closes it');
  assert.equal(esc.filas[0].boton.focused, true);
  assert.equal(esc.filas[0].boton.attrs['aria-pressed'], 'false');
}

/* El clic de ratón sobre el botón revela el resumen pero no toma el foco. */
{
  const esc = escenario();
  esc.filas[0].boton.fire('click', esc.filas[0].boton, { detail: 1 });
  assert.equal(esc.panel.hidden, false);
  assert.equal(esc.panel.focused, undefined, 'a mouse click on the button does not steal focus');
  assert.equal(esc.desplazamientos.length, 1, 'a mouse click still reveals the summary');
}

/* Un resumen ya visible no provoca saltos, pero el foco de teclado sí llega. */
{
  const esc = escenario({ resumen: 300 });
  esc.filas[0].tr.click(esc.filas[0].texto);
  assert.deepEqual(esc.desplazamientos, [], 'a summary already in view is not scrolled');
  esc.filas[0].boton.fire('click', esc.filas[0].boton, { detail: 0 });
  esc.filas[0].boton.fire('click', esc.filas[0].boton, { detail: 0 });
  assert.equal(esc.panel.hidden, false);
  assert.equal(esc.panel.focused, true, 'keyboard selection focuses a visible summary');
  assert.deepEqual(esc.desplazamientos, [], 'no jump when the summary is already visible');
}

/* Cambiar de fila revela el resumen nuevo, también al volver hacia arriba. */
{
  const esc = escenario();
  esc.panel.scrollTop = 240;
  esc.filas[0].tr.click(esc.filas[0].texto);
  esc.panel.rect = { top: 1600, bottom: 2500, height: 900 };
  esc.filas[1].tr.click(esc.filas[1].texto);
  assert.equal(esc.panel.scrollTop, 0, 'switching rows resets the summary scroll');
  assert.equal(esc.filas[1].boton.attrs['aria-pressed'], 'true');
  assert.equal(esc.filas[0].boton.attrs['aria-pressed'], 'false');
  esc.panel.rect = { top: -500, bottom: 400, height: 900 };
  esc.filas[0].tr.click(esc.filas[0].texto);
  assert.deepEqual(esc.desplazamientos, [
    revelarBajoCabecera(1431, 57),
    revelarBajoCabecera(1600, 57),
    revelarBajoCabecera(-500, 57),
  ], 'each selection reveals its own summary, including upward switches');
}

/* Escritorio: abre igual que antes, sin desplazar la página ni mover el foco. */
{
  const esc = escenario({ apilada: false });
  esc.filas[0].tr.click(esc.filas[0].texto);
  assert.equal(esc.panel.hidden, false, 'desktop: row click still opens the summary');
  esc.filas[0].boton.fire('click', esc.filas[0].boton, { detail: 0 });
  assert.equal(esc.panel.hidden, true, 'desktop: the native button still toggles');
  esc.filas[0].boton.fire('click', esc.filas[0].boton, { detail: 0 });
  assert.equal(esc.panel.hidden, false);
  assert.equal(esc.panel.focused, undefined, 'desktop: keyboard selection never moves focus into the summary');
  assert.deepEqual(esc.desplazamientos, [], 'desktop: the page is never scrolled');
  esc.filaHistorica.tr.click(esc.filaHistorica.texto);
  assert.equal(esc.filaHistorica.boton.attrs['aria-pressed'], 'false',
    'desktop historical rows keep button-only selection');
  assert.deepEqual(esc.desplazamientos, [], 'desktop historical rows never scroll the page');
}

/* El histórico comparte panel y controlador: el foco también llega al resumen. */
{
  const esc = escenario();
  assert.equal(esc.panel.attrs.tabindex, '-1', 'the controller marks the shared panel focusable');
  esc.filaHistorica.tr.click(esc.filaHistorica.texto);
  assert.equal(esc.panel.hidden, true, 'narrow historical rows still ignore row clicks');
  assert.deepEqual(esc.desplazamientos, [], 'a row click on history does not reveal anything');
  esc.filaHistorica.boton.fire('click', esc.filaHistorica.boton, { detail: 0 });
  assert.equal(esc.panel.hidden, false);
  assert.equal(esc.panel.focused, true, 'narrow history selection moves focus into the summary');
  assert.deepEqual(esc.desplazamientos, [revelarBajoCabecera(1431, 57)],
    'narrow history selection reveals the summary too');
}

/* Guardas: sin scrollBy disponible no falla; sin geometría medible no falla. */
{
  const esc = escenario({ desplazar: false });
  esc.filas[0].boton.fire('click', esc.filas[0].boton, { detail: 0 });
  assert.equal(esc.panel.hidden, false, 'narrow selection opens the summary without scrollBy support');
  assert.equal(esc.panel.focused, true, 'focus still reaches the summary without scrollBy');
  assert.deepEqual(esc.desplazamientos, []);
}
/* Si el panel no se puede marcar, el foco llega por el control de cierre. */
{
  const esc = escenario({ etiquetable: false });
  esc.filas[0].boton.fire('click', esc.filas[0].boton, { detail: 0 });
  assert.equal(esc.panel.attrs.tabindex, undefined, 'the panel is not marked when that is unsupported');
  assert.equal(esc.close.focused, true, 'without a focusable panel the close control receives focus');
}
{
  const esc = escenario();
  esc.panel.getBoundingClientRect = () => null;
  esc.filas[0].tr.click(esc.filas[0].texto);
  assert.equal(esc.panel.hidden, false, 'an unmeasurable panel still opens');
  assert.deepEqual(esc.desplazamientos, [], 'an unmeasurable panel is not revealed blindly');
}
console.log('PASS: legacy aside reveal below the measured sticky header, keyboard focus, desktop unchanged');
