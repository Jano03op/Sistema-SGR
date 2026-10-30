/* Public DOM interactions for the progressive disclosure controller. */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
class Element {
  constructor() { this.hidden = true; this.attrs = {}; this.handlers = {}; this.dataset = {}; }
  setAttribute(k, v) { this.attrs[k] = v; }
  getAttribute(k) { return this.attrs[k]; }
  addEventListener(k, fn) { this.handlers[k] = fn; }
  focus() { this.focused = true; }
  click() { this.handlers.click(); }
}
const content = { replaceChildren() {} };
const close = new Element();
const panel = new Element();
panel.querySelector = (selector) => selector === '.tubo-ficha-contenido' ? content : close;
const buttons = [new Element(), new Element()];
buttons.forEach((button, i) => {
  button.dataset.ficha = 'fixture-' + i;
  button.row = { classList: { toggle(name, active) { button.selected = active; } } };
  button.closest = () => button.row;
  button.parentElement = { querySelector: () => new Element() };
});
class Template { constructor() { this.content = { cloneNode: () => ({}) }; } }
const templates = [new Template(), new Template()];
const document = {
  getElementById: (id) => id === 'tubo-ficha' ? panel : id === 'tubo-ficha-cerrar' ? close : templates[Number(id.slice(-1))],
  querySelectorAll: () => buttons,
};
vm.runInNewContext(fs.readFileSync(__dirname + '/../static/agenda/tubo-mesa.js', 'utf8'), {
  document, HTMLTemplateElement: Template,
  URLSearchParams, window: { location: { search: '' } },
});
assert.equal(panel.hidden, true, 'summary starts closed');
buttons[0].click();
assert.equal(panel.hidden, false);
assert.equal(buttons[0].attrs['aria-pressed'], 'true');
buttons[0].click();
assert.equal(panel.hidden, true, 'clicking the selected activity closes its summary');
assert.equal(buttons[0].attrs['aria-pressed'], 'false');
buttons[0].click();
buttons[1].click();
assert.equal(panel.hidden, false);
assert.equal(buttons[0].selected, false);
assert.equal(buttons[1].selected, true);
close.click();
assert.equal(panel.hidden, true);
assert.equal(buttons[1].attrs['aria-pressed'], 'false');
assert.equal(buttons[1].focused, true, 'close returns keyboard focus');
buttons[0].click();
panel.handlers.keydown({ key: 'Escape', preventDefault() {} });
assert.equal(panel.hidden, true);
assert.equal(buttons[0].focused, true);
console.log('PASS: initially closed, toggle, switch, close, Escape, focus restoration');
