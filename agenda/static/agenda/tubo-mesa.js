/* Mejora progresiva: clona únicamente los campos autorizados por el servidor. */
(() => {
  'use strict';
  const panel = document.getElementById('tubo-ficha');
  if (!panel) return;
  const contenido = panel.querySelector('.tubo-ficha-contenido');
  const cerrar = document.getElementById('tubo-ficha-cerrar');
  const botones = Array.from(document.querySelectorAll('.agenda-tubo .tubo-select'));
  if (!contenido || !cerrar || !botones.length) return;
  let seleccion = null;

  function ocultar() {
    const anterior = seleccion;
    panel.hidden = true;
    seleccion = null;
    botones.forEach((boton) => {
      boton.setAttribute('aria-pressed', 'false');
      boton.closest('tr').classList.toggle('tubo-seleccionada', false);
    });
    if (anterior) anterior.focus();
  }

  function seleccionar(boton) {
    if (seleccion === boton) { ocultar(); return; }
    const ficha = document.getElementById(boton.dataset.ficha);
    if (!(ficha instanceof HTMLTemplateElement)) return;
    contenido.replaceChildren(ficha.content.cloneNode(true));
    seleccion = boton;
    panel.hidden = false;
    botones.forEach((opcion) => {
      const activa = opcion === boton;
      opcion.setAttribute('aria-pressed', String(activa));
      opcion.closest('tr').classList.toggle('tubo-seleccionada', activa);
    });
  }
  cerrar.addEventListener('click', ocultar);
  const escape = (evento) => {
    if (evento.key === 'Escape' && seleccion) { evento.preventDefault(); ocultar(); }
  };
  panel.addEventListener('keydown', escape);
  botones.forEach((boton) => {
    boton.addEventListener('click', () => seleccionar(boton));
    boton.addEventListener('keydown', escape);
    boton.hidden = false;
    boton.parentElement.querySelector('.tubo-titulo-sin-js').hidden = true;
  });
})();
