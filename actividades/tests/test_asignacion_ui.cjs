/* T2 (S1/S5-S6): contrato público del realce progresivo del cupo del
   destinatario (actividades/static/actividades/asignacion-ui.js) sobre un DOM
   mínimo. Sin navegador: fetch, DOMParser y window.location son talones. */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const FUENTE = fs.readFileSync(__dirname + '/../static/actividades/asignacion-ui.js', 'utf8');

(async () => {
  /* La mejora es de solo lectura: nunca inyecta HTML de la respuesta. */
  assert.ok(!FUENTE.includes('innerHTML'), 'the response is read with textContent, never innerHTML');

  const NEUTRO = 'Seleccione un funcionario para consultar su cupo.';
  const REAL = '5 de 7 disponibles';

  /* Select de ítems mínimo: reemplaza sus opciones con documento.createElement
     y conserva la selección previa cuando el servidor la ofrece. */
  function crearSelect(items, valor = '') {
    const opciones = items.map(([v, t]) => ({ value: v, textContent: t, selected: v === valor }));
    return {
      value: valor,
      options: opciones,
      handlers: {},
      form: null,
      replaceChildren(...nuevas) { this.options = nuevas; },
      addEventListener(tipo, fn) { (this.handlers[tipo] = this.handlers[tipo] || []).push(fn); },
    };
  }

  /* Página viva: píldora de cupo, formulario con su select de funcionario y las
     dos pestañas compartidas con sus href actuales. */
  function pagina({ textoInicial = NEUTRO, hrefsIniciales = ['', ''], items = null, itemInicial = '' } = {}) {
    const valor = { textContent: textoInicial };
    const pill = {
      querySelector: (selector) =>
        selector === '[data-asignacion-cupo-valor]' ? valor : null,
    };
    const pestañas = hrefsIniciales.map((href) => ({
      attrs: href ? { href } : {},
      getAttribute(nombre) { return this.attrs[nombre] ?? null; },
      setAttribute(nombre, v) { this.attrs[nombre] = String(v); },
    }));
    const select = { value: '', handlers: {} };
    const item = items ? crearSelect(items, itemInicial) : null;
    const controles = { funcionario: select, ...(item ? { item } : {}) };
    const formulario = {
      elements: { ...controles, namedItem: (nombre) => controles[nombre] || null },
    };
    if (item) {
      item.form = {
        addEventListener(tipo, fn) { if (tipo === 'change') select.handlers.formularioChange = fn; },
      };
    }
    const document = {
      querySelector: (selector) => {
        if (selector === '[data-asignacion-cupo]') return pill;
        if (selector === 'form') return { elements: { namedItem: () => null } }; // El formulario de salida precede a la asignación.
        if (selector === '.asignacion-contenido form') return formulario;
        return null;
      },
      querySelectorAll: (selector) =>
        selector === '.ui-segmented-tab' ? pestañas : [],
      createElement: () => ({ value: '', textContent: '' }),
    };
    const window = { location: { pathname: '/asignar/' } };
    const pendientes = [];
    const fetch = (url) => new Promise((resuelve, rechaza) =>
      pendientes.push({ url, resuelve, rechaza }));
    select.addEventListener = (tipo, fn) => {
      (select.handlers[tipo] = select.handlers[tipo] || []).push(fn);
    };
    vm.runInNewContext(FUENTE, { document, window, fetch, DOMParser });
    return {
      valor, pestañas, select, item, pendientes,
      fire() { (select.handlers.change || []).forEach((fn) => fn()); },
    };
  }

  /* Respuesta de red: el cuerpo es el documento completo de la ruta; DOMParser
     lo convierte en el documento simulado registrado por la prueba. */
  const documentos = new Map();
  function DOMParser() {}
  DOMParser.prototype.parseFromString = (cuerpo, tipo) => documentos.get(cuerpo) || null;
  function respuesta() {
    return { ok: true, text: () => Promise.resolve('HTML') };
  }
  function documentoParseado({ texto = NEUTRO, hrefs = ['', ''], items = null } = {}) {
    return {
      querySelector: (selector) => {
        if (selector === '[data-asignacion-cupo-valor]') return { textContent: texto };
        if (selector === ".asignacion-contenido select[name='item']" && items) {
          return { options: items.map(([value, text]) => ({ value, textContent: text, selected: false })) };
        }
        return null;
      },
      querySelectorAll: (selector) =>
        selector === '.ui-segmented-tab'
          ? hrefs.map((href) => ({ getAttribute: (n) => (n === 'href' ? href : null) }))
          : [],
      createElement: () => ({ value: '', textContent: '' }),
    };
  }

  async function alienta(veces = 4) {
    for (let i = 0; i < veces; i += 1) await new Promise(setImmediate);
  }

  /* Un cambio consulta la misma ruta con solo la llave del GET compartido. */
  {
    const esc = pagina();
    esc.select.value = '7';
    esc.fire();
    await alienta();
    assert.equal(esc.pendientes.length, 1);
    assert.equal(esc.pendientes[0].url, '/asignar/?funcionario_cupo=7');
    documentos.set('HTML', documentoParseado({
      texto: REAL,
      hrefs: ['/asignar/?funcionario_cupo=7', '/compromisos/nuevo/?funcionario_cupo=7'],
    }));
    esc.pendientes[0].resuelve(respuesta());
    await alienta();
    assert.equal(esc.valor.textContent, REAL, 'the parsed marker updates the pill');
    assert.equal(esc.pestañas[0].attrs.href, '/asignar/?funcionario_cupo=7',
      'both tabs carry the selected authorized recipient');
    assert.equal(esc.pestañas[1].attrs.href, '/compromisos/nuevo/?funcionario_cupo=7');
  }

  /* Selección vacía: la ruta sin llave conserva los enlaces sin query. */
  {
    const esc = pagina({
      hrefsIniciales: ['/asignar/?funcionario_cupo=7', '/compromisos/nuevo/?funcionario_cupo=7'],
    });
    esc.select.value = '';
    esc.fire();
    await alienta();
    assert.equal(esc.pendientes[0].url, '/asignar/', 'empty selection re-asks without the key');
    documentos.set('HTML', documentoParseado({ hrefs: ['/asignar/', '/compromisos/nuevo/'] }));
    esc.pendientes[0].resuelve(respuesta());
    await alienta();
    assert.equal(esc.valor.textContent, NEUTRO);
    assert.equal(esc.pestañas[0].attrs.href, '/asignar/', 'tab hrefs drop the stale query');
    assert.equal(esc.pestañas[1].attrs.href, '/compromisos/nuevo/');
  }

  /* Cambios rápidos: la respuesta tardía de la primera elección se ignora. */
  {
    const esc = pagina();
    esc.select.value = '1';
    esc.fire();
    await alienta();
    const tarde = esc.pendientes[0];
    esc.select.value = '2';
    esc.fire();
    await alienta();
    const nueva = esc.pendientes[1];
    assert.notEqual(tarde, nueva, 'each change starts its own request');
    documentos.set('HTML', documentoParseado({ texto: '6 de 7 disponibles', hrefs: [] }));
    nueva.resuelve(respuesta());
    await alienta();
    assert.equal(esc.valor.textContent, '6 de 7 disponibles', 'the newest answer wins');
    documentos.set('HTML', documentoParseado({ texto: '3 de 7 disponibles', hrefs: [] }));
    tarde.resuelve(respuesta());
    await alienta();
    assert.equal(esc.valor.textContent, '6 de 7 disponibles',
      'the stale response of the superseded change is ignored');
  }

  /* Fallo de red: aviso en la misma región viva, sin número inventado. */
  {
    const esc = pagina({ hrefsIniciales: ['/asignar/', '/compromisos/nuevo/'] });
    esc.select.value = '7';
    esc.fire();
    await alienta();
    esc.pendientes[0].rechaza(new Error('red'));
    await alienta();
    assert.ok(esc.valor.textContent.includes('No se pudo'), 'the failure is announced');
    assert.ok(!/[0-9] de 7 disponibles/.test(esc.valor.textContent),
      'a network failure never invents a quota');
    assert.equal(esc.pestañas[0].attrs.href, '/asignar/', 'the tabs keep their last real hrefs');
  }

  /* T3: el servidor acota los ítems; se conserva el elegido si sigue vigente. */
  {
    const esc = pagina({ items: [['', 'Seleccione una opción'], ['2', 'Atención — Cargo A'], ['4', 'Otro — Cargo B']], itemInicial: '4' });
    esc.select.value = '7';
    esc.fire();
    await alienta();
    documentos.set('HTML', documentoParseado({
      texto: REAL, items: [['', 'Seleccione una opción'], ['2', 'Atención — Cargo A']],
    }));
    esc.pendientes[0].resuelve(respuesta());
    await alienta();
    assert.equal(esc.item.options.length, 2, 'only the compatible items remain');
    assert.equal(esc.item.value, '', 'an item from another cargo is cleared');
  }

  /* Un ítem compatible conservado por el servidor sigue elegido. */
  {
    const esc = pagina({ items: [['', 'Seleccione una opción'], ['2', 'Atención — Cargo A']], itemInicial: '2' });
    esc.select.value = '7';
    esc.fire();
    await alienta();
    documentos.set('HTML', documentoParseado({ texto: REAL, items: [['', 'Seleccione una opción'], ['2', 'Atención — Cargo A'], ['3', 'Informes — Cargo A']] }));
    esc.pendientes[0].resuelve(respuesta());
    await alienta();
    assert.equal(esc.item.value, '2', 'a still-compatible item stays selected');
  }

  /* Sin marcador de cupo (pantallas propias o legadas) el realce no hace nada. */
  {
    const document = { querySelector: () => null, querySelectorAll: () => [] };
    const window = { location: { pathname: '/compromisos/nuevo/' } };
    const urls = [];
    const fetch = (url) => new Promise((resuelve) => urls.push(url));
    vm.runInNewContext(FUENTE, { document, window, fetch, DOMParser });
    assert.deepEqual(urls, [], 'no request without the cupo marker');
  }

  console.log('asignacion-ui: contratos de cupo progresivo correctos');
})().catch((error) => {
  console.error(error);
  process.exit(1);
});
