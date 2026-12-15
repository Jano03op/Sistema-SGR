/* Comportamiento de la ficha resumen del Coordinador (T2, S2): el selector de
   Período recarga la página sin botón Aplicar; sin JavaScript queda el botón
   de envío dentro de <noscript>. No toca datos ni suma reglas de cálculo. */
(() => {
  for (const form of document.querySelectorAll('form[data-ficha-reactivo]')) {
    form.addEventListener('change', ({ target }) => {
      if (target.matches('select')) form.requestSubmit();
    });
  }
})();
