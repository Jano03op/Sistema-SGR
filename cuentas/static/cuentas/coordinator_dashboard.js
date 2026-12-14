/* Tablero del Coordinador (T1, S1).
   Barra de filtros con recarga automática al cambiar y metodología en un
   modal nativo <dialog>. Solo el inicio del Coordinador carga este script. */
(function () {
  'use strict';
  var panel = document.querySelector('.dos--coordinador');
  if (!panel) return;

  var filtros = panel.querySelector('form[data-dos-auto]');
  if (filtros) {
    filtros.querySelectorAll('select').forEach(function (select) {
      select.addEventListener('change', function () { filtros.requestSubmit(); });
    });
  }

  var boton = document.querySelector('.dos-metodologia[data-dialogo]');
  var dialogo = boton ? document.getElementById(boton.getAttribute('data-dialogo')) : null;
  if (boton && dialogo && typeof dialogo.showModal === 'function') {
    boton.addEventListener('click', function () { dialogo.showModal(); });
  }
})();
