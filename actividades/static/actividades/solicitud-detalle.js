/* Ficha de seguimiento: pestañas accesibles por mejora progresiva (S6/S7).
   Sin JavaScript el marcado servido queda nativo: los enlaces anclan a paneles
   todos visibles. Solo cuando el controlador se activa agrega los roles de
   pestaña, oculta los paneles inactivos y habilita la navegación por teclado.
   La pestaña inicial es «Actualizar avance», salvo que un enlace profundo
   (#actualizar-avance, #reprogramar-compromiso…) o los errores de un formulario
   enlazado elijan otra; los datos y errores enviados se conservan en su panel. */
(() => {
  'use strict';
  const raiz = document.querySelector('[data-pestanas]');
  if (!raiz) return;
  const lista = raiz.querySelector('.detalle-pestanas-lista');
  if (!lista) return;

  const pestanas = [];
  for (const enlace of lista.querySelectorAll('a')) {
    const objetivo = enlace.getAttribute('href') || '';
    if (!objetivo.startsWith('#')) continue;
    const panel = document.getElementById(objetivo.slice(1));
    if (!panel) continue; /* Sin panel el enlace conserva su comportamiento nativo. */
    enlace.id = enlace.id || `pestana-${objetivo.slice(1)}`;
    enlace.setAttribute('role', 'tab');
    enlace.setAttribute('aria-selected', 'false');
    enlace.setAttribute('aria-controls', objetivo.slice(1));
    enlace.setAttribute('tabindex', '-1');
    panel.setAttribute('role', 'tabpanel');
    panel.setAttribute('aria-labelledby', enlace.id);
    panel.hidden = true;
    pestanas.push({ enlace, panel });
  }
  if (!pestanas.length) return;
  lista.setAttribute('role', 'tablist');

  let activa = -1;
  const elegir = (indice) => {
    if (indice === activa) return;
    if (activa > -1) {
      pestanas[activa].panel.hidden = true;
      pestanas[activa].enlace.setAttribute('aria-selected', 'false');
      pestanas[activa].enlace.setAttribute('tabindex', '-1');
    }
    activa = indice;
    pestanas[activa].panel.hidden = false;
    pestanas[activa].enlace.setAttribute('aria-selected', 'true');
    pestanas[activa].enlace.setAttribute('tabindex', '0');
  };

  /* Errores primero: un formulario enlazado se muestra con sus datos. */
  const conErrores = pestanas.findIndex((pestana) =>
    pestana.panel.querySelector('.errorlist') ||
    pestana.panel.querySelector('[aria-invalid="true"]'));
  const porAncla = pestanas.findIndex((pestana) =>
    pestana.panel.id === (window.location.hash || '').slice(1));
  if (conErrores > -1) elegir(conErrores);
  else if (porAncla > -1) elegir(porAncla);
  else elegir(0);

  /* El clic no se cancela: el navegador lleva el hash al panel ya visible. */
  lista.addEventListener('click', (evento) => {
    const enlace = evento.target && evento.target.closest
      ? evento.target.closest('a') : null;
    if (!enlace) return;
    const indice = pestanas.findIndex((pestana) => pestana.enlace === enlace);
    if (indice > -1) elegir(indice);
  });

  /* Navegación por teclado con foco móvil; la activación sigue al foco. */
  lista.addEventListener('keydown', (evento) => {
    let indice = null;
    if (evento.key === 'ArrowRight') indice = (activa + 1) % pestanas.length;
    else if (evento.key === 'ArrowLeft') indice = (activa - 1 + pestanas.length) % pestanas.length;
    else if (evento.key === 'Home') indice = 0;
    else if (evento.key === 'End') indice = pestanas.length - 1;
    if (indice === null) return;
    evento.preventDefault();
    elegir(indice);
    pestanas[activa].enlace.focus();
  });

  /* Un enlace profundo a otro panel cambia la pestaña sin recargar la página. */
  document.addEventListener('hashchange', () => {
    const ancla = window.location.hash.slice(1);
    const indice = pestanas.findIndex((pestana) => pestana.panel.id === ancla);
    if (indice > -1) elegir(indice);
  });
})();
