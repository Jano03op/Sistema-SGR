/* The existing feedback component owns announcements and dismissal. */
(() => {
  const feedback = document.querySelector('.swal-pila');
  if (feedback && feedback.querySelector('.swal')) {
    if (feedback.classList.contains('swal-pila--flotante')) {
      // Toast: no debe empujar el layout ni mover el foco; se oculta solo.
      feedback.querySelectorAll('.swal').forEach((aviso) => {
        let temporizador = setTimeout(() => {
          aviso.classList.add('swal-toast-saliendo');
          setTimeout(() => aviso.remove(), 220);
        }, 4000);
        const pausar = () => clearTimeout(temporizador);
        aviso.addEventListener('mouseenter', pausar);
        aviso.addEventListener('focusin', pausar);
        aviso.addEventListener('mouseleave', () => {
          pausar();
          temporizador = setTimeout(() => aviso.remove(), 1500);
        });
      });
    } else {
      feedback.scrollIntoView({ block: 'start', behavior: 'auto' });
      const header = document.querySelector('.delegado-header');
      if (header && getComputedStyle(header).position === 'sticky') {
        window.scrollBy({ top: -header.getBoundingClientRect().height, behavior: 'auto' });
      }
    }
  }

  const marcarEvidenciaRota = (trigger) => {
    if (trigger) trigger.hidden = true;
    const bloque = trigger ? trigger.closest('[data-evidencia]') : null;
    const linea = bloque ? bloque.closest('.revision-evidencia-linea') || bloque.parentElement : null;
    const vacia = linea ? linea.querySelector('[data-evidencia-vacia]') : null;
    if (vacia) vacia.hidden = false;
  };

  const cargarLightbox = (trigger, drawer) => {
    const lienzo = drawer.querySelector('img');
    if (!lienzo || lienzo.getAttribute('src')) return;
    const fuente = trigger.getAttribute('href');
    if (!fuente) return;
    lienzo.addEventListener('error', () => {
      marcarEvidenciaRota(trigger);
      if (drawer.open) drawer.close();
    }, { once: true });
    lienzo.src = fuente;
  };

  document.querySelectorAll('[data-drawer-trigger]').forEach((trigger) => {
    const drawer = document.getElementById(trigger.dataset.drawerTrigger);
    if (!drawer || typeof drawer.showModal !== 'function') return;
    const close = drawer.querySelector('[data-drawer-close]');
    if (!close) return;
    trigger.addEventListener('click', (event) => {
      if (event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
      event.preventDefault();
      if (drawer.classList.contains('revision-lightbox')) cargarLightbox(trigger, drawer);
      drawer.showModal();
      close.focus();
    });
    close.addEventListener('click', () => drawer.close());
    if (drawer.classList.contains('revision-lightbox')) {
      drawer.addEventListener('keydown', (event) => {
        if (event.key === 'Escape') {
          event.preventDefault();
          drawer.close();
        }
      });
    }
    drawer.addEventListener('close', () => {
      if (!trigger.hidden) trigger.focus();
    });
  });

  // Evidencia: miniatura rota => ocultar el enlace y revelar el placeholder.
  document.querySelectorAll('[data-evidencia] img').forEach((imagen) => {
    const marcar = () => marcarEvidenciaRota(imagen.closest('[data-drawer-trigger]'));
    if (imagen.complete && !imagen.naturalWidth) marcar();
    else imagen.addEventListener('error', marcar, { once: true });
  });

  // Mesa de revisión: paneles 34/66 con desplazamiento independiente dentro del viewport.
  const mesa = document.querySelector('.revision-despacho');
  if (!mesa) return;

  const ajustarAlto = () => {
    const cabecera = document.querySelector('.delegado-header');
    const posicion = cabecera && getComputedStyle(cabecera).position;
    const inicio = posicion === 'sticky' || posicion === 'fixed' ? cabecera.offsetHeight : 0;
    document.documentElement.style.setProperty('--revision-despacho-top', `${inicio}px`);
  };
  ajustarAlto();
  window.addEventListener('resize', ajustarAlto);

  const responsable = mesa.querySelector('.revision-busqueda select');
  if (responsable) responsable.addEventListener('change', () => responsable.form.requestSubmit());

  const filtros = mesa.querySelector('.revision-filtros');
  if (filtros) {
    document.addEventListener('click', (event) => {
      if (filtros.open && !filtros.contains(event.target)) filtros.open = false;
    });
    filtros.addEventListener('keydown', (event) => {
      if (event.key === 'Escape' && filtros.open) {
        filtros.open = false;
        filtros.querySelector('summary').focus();
      }
    });
  }

  const panelDe = (elemento) => {
    let contenedor = elemento.parentElement;
    while (contenedor && contenedor !== document.body) {
      const estilo = getComputedStyle(contenedor);
      const desplazable = (estilo.overflowY === 'auto' || estilo.overflowY === 'scroll')
        && contenedor.scrollHeight > contenedor.clientHeight + 1;
      if (desplazable) return contenedor;
      contenedor = contenedor.parentElement;
    }
    return null;
  };

  const alinearEnPanel = (elemento) => {
    const panel = panelDe(elemento);
    if (!panel) return;
    const rect = elemento.getBoundingClientRect();
    const borde = panel.getBoundingClientRect();
    if (rect.top < borde.top + 8) panel.scrollTop += rect.top - borde.top - 8;
    else if (rect.bottom > borde.bottom - 8) panel.scrollTop += rect.bottom - borde.bottom + 8;
  };

  const actual = document.querySelector('.revision-fila[aria-current]');
  if (actual) {
    alinearEnPanel(actual);
    window.addEventListener('load', () => alinearEnPanel(actual), { once: true });
  }

  // Atajos opt-in: ↑/↓ cambia de actividad, 1/2 marca la decisión.
  const atajo = document.querySelector('[data-revision-atajos]');
  if (!atajo) return;
  const etiquetaAtajo = atajo.closest('label');
  if (etiquetaAtajo) etiquetaAtajo.hidden = false;
  let atajosActivos = false;
  try {
    atajosActivos = sessionStorage.getItem('sgr-revision-atajos') === '1';
  } catch (e) {
    /* Almacenamiento bloqueado: la preferencia vive solo en esta página. */
  }
  atajo.checked = atajosActivos;
  atajo.addEventListener('change', () => {
    atajosActivos = atajo.checked;
    try {
      sessionStorage.setItem('sgr-revision-atajos', atajosActivos ? '1' : '0');
    } catch (e) {
      /* Ignorado si el almacenamiento sigue bloqueado. */
    }
  });

  const conBordeUltimo = (url) => {
    try {
      const destino = new URL(url, window.location.href);
      destino.searchParams.set('borde', 'ultimo');
      return destino.href;
    } catch (e) {
      return url;
    }
  };

  document.addEventListener('keydown', (event) => {
    if (!atajosActivos || event.ctrlKey || event.metaKey || event.altKey || event.shiftKey) return;
    if (document.querySelector('dialog[open]')) return;
    const foco = event.target;
    if (foco instanceof HTMLElement) {
      if (foco.isContentEditable || foco.closest('input:not([type="checkbox"]):not([type="radio"]), select, textarea')) return;
      if (foco.matches('input[type="radio"]') && !['1', '2'].includes(event.key)) return;
    }

    const filas = Array.from(document.querySelectorAll('.revision-filas .revision-fila'));
    if (!filas.length) return;
    const indice = filas.findIndex((fila) => fila.matches('[aria-current]'));

    if (event.key === 'ArrowDown' || event.key === 'ArrowUp') {
      event.preventDefault();
      const bajando = event.key === 'ArrowDown';
      if (indice === -1) {
        const fila = bajando ? filas[0] : filas[filas.length - 1];
        if (fila) window.location.assign(fila.href);
        return;
      }
      if (bajando && indice >= filas.length - 1) {
        const siguiente = document.querySelector('.revision-paginador a[rel="next"]');
        if (siguiente) window.location.assign(siguiente.href);
        return;
      }
      if (!bajando && indice === 0) {
        const previa = document.querySelector('.revision-paginador a[rel="prev"]');
        if (previa) window.location.assign(conBordeUltimo(previa.href));
        return;
      }
      window.location.assign(filas[bajando ? indice + 1 : indice - 1].href);
      return;
    }

    if (event.key === '1' || event.key === '2') {
      const radios = Array.from(document.querySelectorAll('.revision-detalle .revision-opciones input[type="radio"]'));
      const radio = radios[Number(event.key) - 1];
      if (!radio || radio.disabled) return;
      event.preventDefault();
      radio.checked = true;
      radio.focus();
      radio.dispatchEvent(new Event('change', { bubbles: true }));
    }
  });
})();
