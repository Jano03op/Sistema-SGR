const test = require('node:test');
const assert = require('node:assert/strict');
const { readFileSync } = require('node:fs');
const vm = require('node:vm');

function setup(storage) {
  const listeners = {};
  const make = (value = '') => ({ value, hidden: false, textContent: '', attrs: {},
    addEventListener(name, fn) { this[name] = fn; },
    setAttribute(name, val) { this.attrs[name] = val; } });
  const elements = { 'navigation-mode': make('sidebar'), 'navigation-toggle': make(),
    'top-navigation': make(), 'delegado-sidebar': make(), 'navigation-preference': make() };
  const body = { dataset: {}, classList: { toggle(name, state) { body[name] = state; } } };
  const document = { body, getElementById: id => elements[id],
    addEventListener: (name, fn) => { listeners[name] = fn; } };
  vm.runInNewContext(readFileSync('agenda/static/agenda/delegado.js', 'utf8'), { document, localStorage: storage });
  listeners.DOMContentLoaded();
  return { body, elements };
}

test('selector, rail y preferencias son presentación y toleran almacenamiento bloqueado', () => {
  const s = setup({ getItem() { throw Error(); }, setItem() { throw Error(); } });
  const mode = s.elements['navigation-mode'], toggle = s.elements['navigation-toggle'];
  assert.equal(s.body.dataset.navigation, 'sidebar');
  assert.equal(s.elements['top-navigation'].hidden, true);
  toggle.click();
  assert.equal(toggle.attrs['aria-expanded'], 'false');
  mode.value = 'both'; mode.change();
  assert.equal(s.elements['top-navigation'].hidden, false);
  assert.equal(s.body.dataset.navigation, 'both');
  mode.value = 'navbar'; mode.change();
  assert.equal(s.body.dataset.navigation, 'navbar');
  assert.equal(toggle.hidden, true);
});

test('recupera únicamente preferencias válidas', () => {
  const s = setup({ getItem() { return 'navbar'; }, setItem() {} });
  assert.equal(s.body.dataset.navigation, 'navbar');
  const bad = setup({ getItem() { return 'invalid'; }, setItem() {} });
  assert.equal(bad.body.dataset.navigation, 'sidebar');
});
