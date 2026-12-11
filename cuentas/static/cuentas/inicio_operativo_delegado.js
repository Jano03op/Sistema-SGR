/* Inicio compacto del Delegado (T2): selector de Período reactivo.
   Elegir un período envía el mismo GET del formulario; sin JS, el botón
   neutro dentro de <noscript> hace el mismo envío. Alcance: un solo
   formulario del inicio identificado por su atributo de datos. */
(function () {
  'use strict';
  var formulario = document.querySelector('form[data-inicio-periodo]');
  var selector = formulario ? formulario.querySelector('select[data-inicio-envio]') : null;
  if (!formulario || !selector) return;
  selector.addEventListener('change', function () {
    if (typeof formulario.requestSubmit === 'function') {
      formulario.requestSubmit();
    } else {
      formulario.submit();
    }
  });
})();
