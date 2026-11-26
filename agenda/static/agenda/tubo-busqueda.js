/* Búsqueda del Tubo al escribir: mejora progresiva.
   Sin JavaScript el formulario sigue funcionando con «Aplicar». Aquí se envía el
   mismo formulario GET poco después de dejar de escribir y se devuelve el foco al
   campo, con el cursor al final, cuando la página se vuelve a cargar. */
(() => {
  'use strict';
  const campo = document.querySelector('[data-busqueda-dinamica]');
  if (!campo || !campo.form) return;
  const formulario = campo.form;
  const CLAVE = 'sgr-tubo-foco-busqueda';
  const ESPERA = 450;
  let temporizador = null;

  try {
    if (sessionStorage.getItem(CLAVE) === '1') {
      sessionStorage.removeItem(CLAVE);
      campo.focus({ preventScroll: true });
      const fin = campo.value.length;
      campo.setSelectionRange(fin, fin);
    }
  } catch (e) { /* el almacenamiento puede no estar disponible */ }

  campo.addEventListener('input', () => {
    clearTimeout(temporizador);
    temporizador = setTimeout(() => {
      try { sessionStorage.setItem(CLAVE, '1'); } catch (e) { /* sin almacenamiento */ }
      if (typeof formulario.requestSubmit === 'function') formulario.requestSubmit();
      else formulario.submit();
    }, ESPERA);
  });
})();
