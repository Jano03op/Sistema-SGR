/* Comportamiento propio de las páginas del Coordinador: grilla y detalle de
   delegaciones (S2/S3). El encabezado reacciona sin botón Aplicar, Metodología
   usa un único diálogo nativo y las tarjetas de cargo filtran la tabla. */
(() => {
  // The combined control still submits the two public GET parameters.
  for (const form of document.querySelectorAll('form[data-resumenes-reactivo]')) {
    const orden = form.querySelector('[data-resumen-orden]');
    orden.disabled = false;
    form.addEventListener('change', ({ target }) => {
      if (!target.matches('select')) return;
      if (target === orden) {
        const opcion = orden.selectedOptions[0];
        form.elements.namedItem('orden').value = opcion.dataset.orden;
        form.elements.namedItem('direccion').value = opcion.dataset.direccion;
      }
      form.requestSubmit();
    });
  }

  // Metodología: diálogo nativo con Escape, foco inicial y cierre en el fondo.
  const abridor = document.querySelector('[data-metodologia-abrir]');
  const dialogo = abridor && document.getElementById(abridor.dataset.metodologiaAbrir);
  if (dialogo && typeof dialogo.showModal === 'function') {
    const cerrar = dialogo.querySelector('[data-metodologia-cerrar]');
    abridor.addEventListener('click', () => {
      dialogo.showModal();
      if (cerrar) cerrar.focus();
    });
    if (cerrar) cerrar.addEventListener('click', () => dialogo.close());
    dialogo.addEventListener('click', ({ target }) => {
      if (target === dialogo) dialogo.close();
    });
    dialogo.addEventListener('close', () => abridor.focus());
  }

  // Cumplimiento por cargo (S3): la tarjeta marcada destaca y filtra la tabla
  // de funcionarios; el pill revierte hacia todos los cargos.
  const primera = document.querySelector('[data-cargo-filtro]');
  const tabla = document.querySelector('.resumen-tabla');
  if (!primera || !tabla) return;
  const pill = document.querySelector('[data-cargo-limpiar]');
  const filas = Array.from(tabla.querySelectorAll('tr[data-persona]'));
  let activo = null;

  function aplicar() {
    for (const tarjeta of document.querySelectorAll('[data-cargo-tarjeta]')) {
      const marcada = tarjeta.dataset.cargoTarjeta === activo;
      tarjeta.classList.toggle('resumen-cargo-seleccionada', marcada);
      const boton = tarjeta.querySelector('[data-cargo-filtro]');
      if (boton) boton.setAttribute('aria-pressed', String(marcada));
    }
    for (const fila of filas) {
      const cargo = fila.querySelector('[data-cargo]');
      fila.hidden = Boolean(activo) && (!cargo || cargo.dataset.cargo !== activo);
    }
    if (pill) pill.hidden = !activo;
  }

  for (const boton of document.querySelectorAll('[data-cargo-filtro]')) {
    boton.addEventListener('click', () => {
      activo = activo === boton.dataset.cargoFiltro ? null : boton.dataset.cargoFiltro;
      aplicar();
    });
  }
  if (pill) {
    pill.addEventListener('click', () => {
      const seleccionado = document.querySelector('[data-cargo-filtro][aria-pressed="true"]');
      activo = null;
      aplicar();
      seleccionado?.focus();
    });
  }
  // El clic en cualquier parte de la tarjeta marca el cargo (S3); el botón
  // interno manda y no se dispara dos veces.
  for (const tarjeta of document.querySelectorAll('[data-cargo-tarjeta]')) {
    tarjeta.addEventListener('click', ({ target }) => {
      if (target.closest('button, a')) return;
      const boton = tarjeta.querySelector('[data-cargo-filtro]');
      if (boton) boton.click();
    });
  }
})();
