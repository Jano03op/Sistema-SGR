/* Tablero de Ítems y Metas: búsqueda en vivo, drawers y guardado encadenado.
   Solo presentación: los endpoints, los campos, las validaciones y las redirecciones
   son los del servidor. Sin JavaScript la página conserva los formularios y los enlaces
   reales de cada drawer. */
(function (root) {
  'use strict';

  const CLAVE_DRAWER = { plantilla: 'vista', funcionario: 'funcionario' };
  const silenciosos = new WeakSet();

  function texto(valor) {
    return String(valor == null ? '' : valor)
      .normalize('NFD')
      .replace(/[\u0300-\u036f]/g, '')
      .toLowerCase()
      .trim();
  }

  function numero(valor) {
    // Acepta «-30», «+10» y etiquetas como «10 pts»; el signo forma parte del dato.
    const encontrado = String(valor == null ? '' : valor).match(/-?\d+/);
    return encontrado ? Number(encontrado[0]) : 0;
  }

  /* Misma aritmética que `ponderado_item` + `redondear` del servidor. */
  function ponderado(peso, porcentaje) {
    return (numero(peso) * numero(porcentaje)) / 100;
  }

  function redondear(valor) {
    return Math.round(valor);
  }

  /* ---------------------------------------------------------------- búsqueda */
  function filtrarTarjetas(alcance, consulta) {
    const palabras = texto(consulta).split(/\s+/).filter(Boolean);
    const tarjetas = Array.from(alcance.querySelectorAll('[data-tablero-cargo]'));
    let visibles = 0;
    for (const tarjeta of tarjetas) {
      const nombre = texto(tarjeta.dataset.cargo);
      const coincideCargo = palabras.every(t => nombre.indexOf(t) >= 0);
      let alguna = false;
      for (const fila of tarjeta.querySelectorAll('[data-fila-nombre]')) {
        const coincide = coincideCargo || palabras.every(
          t => texto(fila.dataset.filaNombre).indexOf(t) >= 0);
        fila.hidden = palabras.length ? !coincide : false;
        if (coincide) alguna = true;
      }
      const visible = palabras.length ? (coincideCargo || alguna) : true;
      tarjeta.hidden = !visible;
      if (visible) visibles += 1;
    }
    const aviso = alcance.querySelector('[data-metas-sin-resultados]');
    if (aviso) aviso.hidden = visibles > 0;
    return visibles;
  }

  /* ------------------------------------------------------- ponderación viva */
  function pesosDelFormulario(formulario) {
    let total = 0;
    for (const campo of formulario.querySelectorAll('input[name^="peso_"]')) {
      total += numero(campo.value);
    }
    for (const fija of formulario.querySelectorAll('[data-peso-fijo]')) {
      total += numero(fija.dataset.pesoFijo);
    }
    return total;
  }

  function estadoPonderacion(total, salida, detalle, boton) {
    const listo = total === 100;
    if (salida) {
      salida.textContent = total + '%';
      salida.classList.toggle('mt-falta', !listo);
      salida.classList.toggle('mt-suma', listo);
    }
    if (detalle) {
      detalle.textContent = listo
        ? 'Suma 100%'
        : (total < 100 ? 'Faltan ' + (100 - total) + ' pts' : 'Sobran ' + (total - 100) + ' pts');
      detalle.classList.toggle('mt-falta', !listo);
    }
    if (boton) boton.disabled = !listo;
    return listo;
  }

  function calcularPlantilla(alcance) {
    const formulario = alcance.querySelector('#metas-plantilla');
    if (!formulario) return;
    estadoPonderacion(
      pesosDelFormulario(formulario),
      alcance.querySelector('[data-ponderacion-salida]'),
      alcance.querySelector('[data-ponderacion-estado]'),
      alcance.querySelector('[data-guardar-plantilla]'));
  }

  function calcularIndividual(alcance) {
    const formulario = alcance.querySelector('#metas-individual');
    if (!formulario) return;
    let total = 0;
    let base = 0;
    for (const fila of formulario.querySelectorAll('[data-meta-fila]')) {
      const campo = fila.querySelector('input[name^="peso_"]');
      const peso = campo ? numero(campo.value) : numero(fila.dataset.peso);
      const objetivo = fila.querySelector('input[name^="objetivo_"]');
      const avance = numero(fila.dataset.avance);
      // El avance es del servidor; al editar el objetivo se recalcula el porcentaje
      // con el mismo tope de 120 que usa la vista antes de ponderar.
      const pct = objetivo && objetivo.value && avance
        ? Math.min(120, Math.trunc((avance * 100) / numero(objetivo.value)))
        : numero(fila.dataset.pct);
      total += peso;
      base += ponderado(peso, pct);
    }
    for (const salida of alcance.querySelectorAll('[data-total-individual]')) {
      salida.textContent = total + '%';
    }
    const redondeado = redondear(base);
    const detalle = alcance.querySelector('[data-cumplimiento-base]');
    if (detalle) detalle.textContent = redondeado;
    const ajuste = alcance.querySelector('#ajuste-reconocimientos');
    const delta = ajuste ? numero(ajuste.textContent) : 0;
    const final = alcance.querySelector('#cumplimiento-total');
    if (final) final.textContent = Math.min(120, Math.max(0, redondeado + delta)) + '%';
    estadoPonderacion(total, null, null, alcance.querySelector('[data-guardar-todo]'));
  }

  function actualizarReconocimientos(alcance) {
    const formulario = alcance.querySelector('#metas-reconocimientos');
    if (!formulario) return;
    for (const tarjeta of formulario.querySelectorAll('[data-reco-card]')) {
      const estado = tarjeta.querySelector('[data-reco-estado]');
      const entrada = tarjeta.querySelector('input[type="number"]');
      if (!estado) continue;
      const cantidad = numero(tarjeta.dataset.recoCantidad);
      const tipo = tarjeta.dataset.recoTipo;
      const referencia = entrada && entrada.value !== '' ? numero(entrada.value) : null;
      if (referencia === null) {
        estado.textContent = 'Sin objetivo';
        estado.className = 'mc-reco-estado';
        continue;
      }
      const cumple = tipo === 'felicitaciones' ? cantidad >= referencia : cantidad <= referencia;
      estado.textContent = tipo === 'felicitaciones'
        ? (cumple ? 'Mínimo alcanzado' : 'Mínimo pendiente')
        : (cumple ? 'Dentro del máximo' : 'Máximo superado');
      estado.className = 'mc-reco-estado ' + (cumple ? 'mc-reco-ok' : 'mc-reco-alerta');
    }
  }

  function recalcular(alcance) {
    calcularPlantilla(alcance);
    calcularIndividual(alcance);
  }

  /* ----------------------------------------------------------------- drawers */
  function enfocar(drawer) {
    const objetivo = drawer.querySelector('[data-cerrar-drawer]')
      || drawer.querySelector('h2')
      || drawer;
    if (objetivo && objetivo.focus) objetivo.focus();
  }

  function limpiarUrl(clave) {
    if (!root.history || !root.history.replaceState) return;
    try {
      const url = new root.URL(root.location.href);
      url.searchParams.delete(clave);
      root.history.replaceState(null, '', url.pathname + url.search + url.hash);
    } catch (_) { /* la URL queda como estaba */ }
  }

  function abridorDe(alcance, drawer) {
    if (drawer.dataset.drawer === 'plantilla') {
      return alcance.querySelector('[data-plantilla-cargo="' + drawer.dataset.drawerCargo + '"]');
    }
    return alcance.querySelector('[data-fila-persona="' + drawer.dataset.drawerPersona + '"]');
  }

  function cerrar(drawer, silencioso) {
    if (!drawer || !drawer.open) return;
    if (silencioso) silenciosos.add(drawer);
    drawer.close();
  }

  function abrir(alcance, drawer) {
    for (const otro of alcance.querySelectorAll('dialog[data-drawer][open]')) {
      if (otro !== drawer) cerrar(otro, true);
    }
    if (!drawer.open) drawer.showModal();
    enfocar(drawer);
  }

  function prepararDrawer(alcance, drawer, abiertoAlCargar) {
    drawer.addEventListener('close', () => {
      if (silenciosos.has(drawer)) {
        silenciosos.delete(drawer);
        return;
      }
      limpiarUrl(CLAVE_DRAWER[drawer.dataset.drawer] || 'vista');
      const abridor = abridorDe(alcance, drawer);
      if (abridor && abridor.focus) abridor.focus();
    });
    drawer.addEventListener('click', evento => {
      if (evento.target === drawer) cerrar(drawer);      // clic en el fondo
    });
    if (abiertoAlCargar) {
      cerrar(drawer, true);
      drawer.showModal();
      enfocar(drawer);
    }
  }

  /* El enlace real sigue siendo la vía sin JavaScript; con JavaScript solo se abre
     en el sitio cuando su contenido ya está renderizado para ese cargo o persona. */
  function drawerDelEnlace(alcance, enlace) {
    if (enlace.dataset.abrirDrawer === 'plantilla') {
      const drawer = alcance.querySelector('[data-drawer="plantilla"]');
      return drawer && drawer.dataset.drawerCargo === enlace.dataset.plantillaCargo
        ? drawer : null;
    }
    if (enlace.dataset.abrirDrawer === 'funcionario') {
      const drawer = alcance.querySelector('[data-drawer="funcionario"]');
      return drawer && drawer.dataset.drawerPersona === enlace.dataset.filaPersona
        ? drawer : null;
    }
    return null;
  }

  /* -------------------------------------------------------------- guardado */
  function guardarEncadenado(evento, alcance) {
    const boton = evento.submitter;
    if (!boton || !boton.hasAttribute('data-guardar-todo')) return;   // p. ej. «Restablecer»
    const formulario = evento.target;
    const reconocimientos = alcance.querySelector('#metas-reconocimientos');
    if (!reconocimientos || typeof root.fetch !== 'function') return;   // envío normal
    evento.preventDefault();
    if (boton.dataset.enviando === '1') return;
    boton.dataset.enviando = '1';
    boton.disabled = true;
    const estado = alcance.querySelector('[data-status]');
    if (estado) estado.textContent = 'Guardando cambios…';
    const destino = formulario.getAttribute('action') || root.location.href;
    root.fetch(destino, {
      method: 'POST',
      body: new root.FormData(reconocimientos),
      credentials: 'same-origin',
      redirect: 'follow',
    }).then(respuesta => {
      if (!respuesta.ok) {
        throw new Error(respuesta.status === 400
          ? 'Revise las metas de felicitaciones y reclamos: el servidor rechazó los valores.'
          : 'No se pudieron guardar las metas de felicitaciones y reclamos.');
      }
      formulario.submit();      // guarda las metas individuales y muestra su mensaje
    }).catch(error => {
      if (estado) {
        estado.textContent = (error && error.message)
          ? error.message
          : 'No se pudieron guardar los cambios. Intente nuevamente.';
      }
      boton.dataset.enviando = '0';
      boton.disabled = false;
    });
  }

  /* --------------------------------------------------------------- arranque */
  function iniciar(documento) {
    const alcance = documento.querySelector('[data-metas-tablero]');
    if (!alcance) return;
    // Con JavaScript el pie «Guardar cambios» encadena ambas escrituras; los
    // botones de respaldo quedan solo para el envío sin JS.
    for (const respaldo of alcance.querySelectorAll('[data-fallback-guardado]')) {
      respaldo.hidden = true;
    }
    const buscador = alcance.querySelector('[data-metas-buscador]');
    if (buscador) {
      buscador.addEventListener('input', () => filtrarTarjetas(alcance, buscador.value));
    }
    const periodo = alcance.querySelector('[data-metas-periodo]');
    if (periodo && periodo.form) {
      periodo.addEventListener('change', () => {
        if (periodo.form.requestSubmit) periodo.form.requestSubmit();
        else periodo.form.submit();
      });
    }
    const reconocimientos = alcance.querySelector('#metas-reconocimientos');
    if (reconocimientos) {
      reconocimientos.addEventListener('input', () => actualizarReconocimientos(alcance));
      actualizarReconocimientos(alcance);
    }
    for (const drawer of alcance.querySelectorAll('dialog[data-drawer]')) {
      prepararDrawer(alcance, drawer, drawer.open);
    }
    alcance.addEventListener('click', evento => {
      const cerrarBoton = evento.target.closest('[data-cerrar-drawer]');
      if (cerrarBoton) {
        const drawer = cerrarBoton.closest('dialog[data-drawer]');
        if (drawer && drawer.open) {
          evento.preventDefault();
          cerrar(drawer);
        }
        return;
      }
      const quitar = evento.target.closest('[data-quitar-fila]');
      if (quitar) {
        const fila = quitar.closest('tr');
        if (fila) {
          for (const campo of fila.querySelectorAll(
            'input[name^="peso_"], input[name^="objetivo_"]')) {
            campo.value = '';
          }
          fila.classList.add('mt-fila-quitada');
          calcularPlantilla(alcance);
        }
        return;
      }
      const enlace = evento.target.closest('[data-abrir-drawer]');
      if (!enlace) return;
      const drawer = drawerDelEnlace(alcance, enlace);
      if (!drawer) return;        // el enlace navega y el servidor abre el drawer
      evento.preventDefault();
      abrir(alcance, drawer);
    });
    alcance.addEventListener('input', evento => {
      const nombre = evento.target.name || '';
      if (nombre.indexOf('peso_') === 0 || nombre.indexOf('objetivo_') === 0) recalcular(alcance);
    });
    const individual = alcance.querySelector('#metas-individual');
    if (individual) {
      individual.addEventListener('submit', evento => guardarEncadenado(evento, alcance));
    }
    recalcular(alcance);
    const cuerpo = alcance.querySelector('[data-workspace]');
    if (cuerpo && typeof root.MutationObserver === 'function') {
      // La tabla de la plantilla se vuelve a pintar al editar un ítem.
      const observador = new root.MutationObserver(() => calcularPlantilla(alcance));
      observador.observe(cuerpo, { childList: true, subtree: true });
    }
  }

  if (typeof module !== 'undefined' && module.exports) {
    module.exports = { texto, numero, ponderado, redondear, filtrarTarjetas, pesosDelFormulario };
  }
  if (root.document) {
    if (root.document.readyState === 'loading') {
      root.document.addEventListener('DOMContentLoaded', () => iniciar(root.document));
    } else {
      iniciar(root.document);
    }
  }
})(typeof window === 'undefined' ? globalThis : window);
